from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.roles import CREATOR_GROUP, MODERATOR_GROUP
from community.models import CreatorApplication, ReviewStatus
from community.services import review_creator_application

User = get_user_model()
PASSWORD = 'Str0ng-Atlas-Passw0rd!'
MOTIVATION = (
    'I have spent years travelling across the Balkans and studying regional architecture, '
    'road signs and languages, and I would love to share that knowledge with others.'
)


def create_user(username, *groups, **extra):
    user = User.objects.create_user(username, f'{username}@example.com', PASSWORD, **extra)
    for name in groups:
        user.groups.add(Group.objects.get(name=name))
    return user


def is_creator(user):
    return User.objects.get(pk=user.pk).is_creator


class ApplicationSubmissionTests(TestCase):
    def setUp(self):
        self.user = create_user('learner')
        self.apply_url = reverse('community:apply')

    def test_anonymous_users_are_redirected_to_login(self):
        for url in (self.apply_url, reverse('community:my-applications')):
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_learner_can_submit_application(self):
        self.client.force_login(self.user)

        response = self.client.post(self.apply_url, {'motivation': MOTIVATION})

        self.assertRedirects(response, reverse('community:my-applications'))
        application = CreatorApplication.objects.get()
        self.assertEqual(application.applicant, self.user)
        self.assertEqual(application.status, ReviewStatus.PENDING)
        self.assertIsNone(application.reviewed_by)
        self.assertFalse(is_creator(self.user))

    def test_short_motivation_is_rejected(self):
        self.client.force_login(self.user)

        response = self.client.post(self.apply_url, {'motivation': 'Too short.'})

        self.assertIn('motivation', response.context['form'].errors)
        self.assertFalse(CreatorApplication.objects.exists())

    def test_tampered_applicant_and_status_are_ignored(self):
        other = create_user('other')
        self.client.force_login(self.user)

        self.client.post(self.apply_url, {
            'motivation': MOTIVATION,
            'applicant': other.pk,
            'status': ReviewStatus.APPROVED,
            'reviewed_by': self.user.pk,
        })

        application = CreatorApplication.objects.get()
        self.assertEqual(application.applicant, self.user)
        self.assertEqual(application.status, ReviewStatus.PENDING)
        self.assertIsNone(application.reviewed_by)
        self.assertFalse(is_creator(self.user))

    def test_duplicate_pending_application_is_blocked(self):
        CreatorApplication.objects.create(applicant=self.user, motivation=MOTIVATION)
        self.client.force_login(self.user)

        response = self.client.post(self.apply_url, {'motivation': MOTIVATION})

        self.assertRedirects(response, reverse('community:my-applications'))
        self.assertEqual(CreatorApplication.objects.count(), 1)

    def test_database_rejects_second_pending_application(self):
        CreatorApplication.objects.create(applicant=self.user, motivation=MOTIVATION)

        with self.assertRaises(IntegrityError), transaction.atomic():
            CreatorApplication.objects.create(applicant=self.user, motivation=MOTIVATION)

    def test_existing_creator_cannot_apply(self):
        creator = create_user('creator', CREATOR_GROUP)
        self.client.force_login(creator)

        self.assertRedirects(self.client.get(self.apply_url), reverse('community:my-applications'))
        self.client.post(self.apply_url, {'motivation': MOTIVATION})
        self.assertFalse(CreatorApplication.objects.exists())

    def test_rejected_user_can_apply_again(self):
        CreatorApplication.objects.create(
            applicant=self.user,
            motivation=MOTIVATION,
            status=ReviewStatus.REJECTED,
            reviewed_at=timezone.now(),
        )
        self.client.force_login(self.user)

        self.client.post(self.apply_url, {'motivation': MOTIVATION})

        self.assertEqual(self.user.creator_applications.count(), 2)
        self.assertTrue(self.user.creator_applications.filter(status=ReviewStatus.PENDING).exists())

    def test_application_history_only_shows_own_applications(self):
        other = create_user('other')
        CreatorApplication.objects.create(applicant=other, motivation=MOTIVATION + ' OTHER-USER')
        CreatorApplication.objects.create(applicant=self.user, motivation=MOTIVATION)
        self.client.force_login(self.user)

        response = self.client.get(reverse('community:my-applications'))

        self.assertEqual(list(response.context['applications']), list(self.user.creator_applications.all()))
        self.assertNotContains(response, 'OTHER-USER')


class ApplicationReviewTests(TestCase):
    def setUp(self):
        self.applicant = create_user('applicant')
        self.moderator = create_user('moderator', MODERATOR_GROUP)
        self.application = CreatorApplication.objects.create(applicant=self.applicant, motivation=MOTIVATION)
        self.review_url = reverse('community:review-detail', args=[self.application.pk])

    def assert_still_pending(self):
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ReviewStatus.PENDING)
        self.assertFalse(is_creator(self.applicant))

    def test_learners_and_creators_cannot_access_review_pages(self):
        for user in (create_user('learner'), create_user('creator', CREATOR_GROUP)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('community:review-list')).status_code, 403)
            self.assertEqual(self.client.get(self.review_url).status_code, 403)

    def test_unauthorised_user_cannot_approve_via_post(self):
        self.client.force_login(self.applicant)

        response = self.client.post(self.review_url, {'decision': 'approve'})

        self.assertEqual(response.status_code, 403)
        self.assert_still_pending()

    def test_service_rejects_unauthorised_reviewer(self):
        with self.assertRaises(PermissionDenied):
            review_creator_application(self.application, create_user('learner'), approve=True)
        self.assert_still_pending()

    def test_moderator_approval_assigns_creator_group(self):
        self.client.force_login(self.moderator)

        response = self.client.post(self.review_url, {'decision': 'approve', 'review_note': 'Welcome!'})

        self.assertRedirects(response, reverse('community:review-list'))
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ReviewStatus.APPROVED)
        self.assertEqual(self.application.reviewed_by, self.moderator)
        self.assertIsNotNone(self.application.reviewed_at)
        applicant = User.objects.get(pk=self.applicant.pk)
        self.assertTrue(applicant.groups.filter(name=CREATOR_GROUP).exists())
        self.assertTrue(applicant.has_perm('learning.add_guide'))

    def test_moderator_rejection_records_reason_without_granting_creator(self):
        self.client.force_login(self.moderator)

        self.client.post(self.review_url, {'decision': 'reject', 'review_note': 'Please add more detail.'})

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ReviewStatus.REJECTED)
        self.assertEqual(self.application.review_note, 'Please add more detail.')
        self.assertEqual(self.application.reviewed_by, self.moderator)
        self.assertFalse(is_creator(self.applicant))

    def test_reviewed_application_cannot_be_reviewed_again(self):
        review_creator_application(self.application, self.moderator, approve=False)

        with self.assertRaises(ValidationError):
            review_creator_application(self.application, self.moderator, approve=True)

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ReviewStatus.REJECTED)
        self.assertFalse(is_creator(self.applicant))

    def test_moderator_cannot_review_own_application(self):
        own = CreatorApplication.objects.create(applicant=self.moderator, motivation=MOTIVATION)

        with self.assertRaises(PermissionDenied):
            review_creator_application(own, self.moderator, approve=True)

        own.refresh_from_db()
        self.assertEqual(own.status, ReviewStatus.PENDING)
        self.assertFalse(is_creator(self.moderator))

    def test_admin_approve_action_assigns_creator_group(self):
        admin_user = create_user('admin', is_staff=True, is_superuser=True)
        self.client.force_login(admin_user)

        self.client.post(
            reverse('admin:community_creatorapplication_changelist'),
            {'action': 'approve_selected', '_selected_action': [self.application.pk]},
        )

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ReviewStatus.APPROVED)
        self.assertEqual(self.application.reviewed_by, admin_user)
        self.assertTrue(is_creator(self.applicant))

    def test_admin_change_form_cannot_set_status_directly(self):
        admin_user = create_user('admin', is_staff=True, is_superuser=True)
        self.client.force_login(admin_user)

        self.client.post(
            reverse('admin:community_creatorapplication_change', args=[self.application.pk]),
            {'status': ReviewStatus.APPROVED, 'review_note': 'note'},
        )

        self.assert_still_pending()
