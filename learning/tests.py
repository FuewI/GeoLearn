import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.roles import CREATOR_GROUP, MODERATOR_GROUP
from geography.models import Continent, Country
from learning.models import Category, Guide, GuideSection
from learning.services import review_guide

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


def create_user(username, *groups, **extra):
    user = User.objects.create_user(username, f'{username}@example.com', 'x', **extra)
    for name in groups:
        user.groups.add(Group.objects.get(name=name))
    return user


def png_upload(name='image.png'):
    buffer = BytesIO()
    Image.new('RGB', (8, 8), '#1f6f50').save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


def create_guide(author, title='Recognising Dutch Architecture', status='draft', sections=1, **extra):
    guide = Guide.objects.create(
        author=author,
        title=title,
        summary='Narrow canal houses and decorated gables.',
        status=status,
        published_at=timezone.now() if status == 'published' else None,
        **extra,
    )
    guide.categories.add(Category.objects.get(slug='architecture'))
    for order in range(1, sections + 1):
        GuideSection.objects.create(guide=guide, order=order, title=f'Part {order}', body='Educational text ' * 3)
    return guide


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class GuideTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.creator = create_user('creator', CREATOR_GROUP)
        self.other_creator = create_user('other_creator', CREATOR_GROUP)
        self.learner = create_user('learner')
        self.moderator = create_user('moderator', MODERATOR_GROUP)

    def guide_data(self, **overrides):
        data = {
            'title': 'Recognising Dutch Architecture',
            'summary': 'Narrow canal houses and decorated gables.',
            'difficulty': 'beginner',
            'categories': [Category.objects.get(slug='architecture').pk],
            'countries': [],
            'image_credit': '',
            'image_source_url': '',
        }
        data.update(overrides)
        return data


class PublicGuideAccessTests(GuideTestCase):
    def test_anyone_can_read_published_guides(self):
        guide = create_guide(self.creator, status='published')

        response = self.client.get(guide.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Part 1')

    def test_unpublished_guides_are_hidden_from_public_and_other_users(self):
        for status in ('draft', 'pending', 'rejected'):
            guide = create_guide(self.creator, title=f'Guide {status}', status=status)
            self.client.logout()
            self.assertEqual(self.client.get(guide.get_absolute_url()).status_code, 404)
            for user in (self.learner, self.other_creator):
                self.client.force_login(user)
                self.assertEqual(self.client.get(guide.get_absolute_url()).status_code, 404)

    def test_owner_and_moderator_can_preview_unpublished_guide(self):
        guide = create_guide(self.creator, status='pending')

        for user in (self.creator, self.moderator):
            self.client.force_login(user)
            self.assertEqual(self.client.get(guide.get_absolute_url()).status_code, 200)

    def test_guide_list_only_shows_published_guides(self):
        published = create_guide(self.creator, title='Published guide', status='published')
        create_guide(self.creator, title='Draft guide')
        create_guide(self.creator, title='Pending guide', status='pending')

        response = self.client.get(reverse('learning:guide-list'))

        self.assertEqual(list(response.context['guides']), [published])

    def test_guide_list_filters(self):
        netherlands = Country.objects.create(
            name='Netherlands', slug='netherlands', iso_alpha2='NL', iso_alpha3='NLD',
            continent=Continent.objects.get(code='EU'),
        )
        dutch = create_guide(self.creator, title='Dutch houses', status='published', difficulty='beginner')
        dutch.countries.add(netherlands)
        flags = create_guide(self.creator, title='Nordic flags', status='published', difficulty='advanced')
        flags.categories.set([Category.objects.get(slug='flags')])
        url = reverse('learning:guide-list')

        def titles(params):
            return [guide.title for guide in self.client.get(url, params).context['guides']]

        self.assertEqual(titles({'country': 'netherlands'}), ['Dutch houses'])
        self.assertEqual(titles({'category': 'flags'}), ['Nordic flags'])
        self.assertEqual(titles({'difficulty': 'advanced'}), ['Nordic flags'])
        self.assertEqual(titles({'q': 'dutch'}), ['Dutch houses'])
        self.assertEqual(titles({'sort': 'title'}), ['Dutch houses', 'Nordic flags'])
        # A tampered filter value is ignored instead of causing an error.
        self.assertEqual(set(titles({'category': 'no-such-category'})), {'Dutch houses', 'Nordic flags'})


class GuideCreationTests(GuideTestCase):
    def test_creator_can_open_dashboard_and_create_page(self):
        self.client.force_login(self.creator)

        self.assertEqual(self.client.get(reverse('learning:creator-dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('learning:guide-create')).status_code, 200)

    def test_learner_cannot_access_creator_pages(self):
        self.client.force_login(self.learner)

        for name in ('learning:creator-dashboard', 'learning:guide-create'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.client.post(reverse('learning:guide-create'), self.guide_data())
        self.assertFalse(Guide.objects.exists())

    def test_anonymous_user_is_sent_to_login(self):
        url = reverse('learning:guide-create')

        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_created_guide_is_owned_draft_regardless_of_submitted_fields(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:guide-create'),
            self.guide_data(author=self.other_creator.pk, status='published', slug='custom'),
        )

        guide = Guide.objects.get()
        self.assertRedirects(response, reverse('learning:section-list', args=[guide.slug]))
        self.assertEqual(guide.author, self.creator)
        self.assertEqual(guide.status, 'draft')
        self.assertEqual(guide.slug, 'recognising-dutch-architecture')

    def test_duplicate_titles_get_unique_slugs(self):
        first = create_guide(self.creator)
        second = create_guide(self.other_creator)

        self.assertNotEqual(first.slug, second.slug)

    def test_form_validation_errors(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:guide-create'),
            self.guide_data(title='Hi', summary='Too short', categories=[]),
        )

        errors = response.context['form'].errors
        self.assertIn('title', errors)
        self.assertIn('summary', errors)
        self.assertIn('categories', errors)
        self.assertFalse(Guide.objects.exists())

    def test_cover_image_requires_credit(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:guide-create'),
            self.guide_data(cover_image=png_upload()),
        )

        self.assertIn('image_credit', response.context['form'].errors)
        self.assertFalse(Guide.objects.exists())

    def test_non_image_upload_is_rejected(self):
        self.client.force_login(self.creator)
        fake = SimpleUploadedFile('cover.png', b'not really an image', content_type='image/png')

        response = self.client.post(
            reverse('learning:guide-create'),
            self.guide_data(cover_image=fake, image_credit='Own work'),
        )

        self.assertIn('cover_image', response.context['form'].errors)


class GuideOwnershipTests(GuideTestCase):
    def setUp(self):
        super().setUp()
        self.guide = create_guide(self.creator, status='published')

    def test_other_creator_cannot_edit_or_delete_by_changing_url(self):
        self.client.force_login(self.other_creator)

        for name in ('learning:guide-update', 'learning:guide-delete', 'learning:section-list'):
            self.assertEqual(self.client.get(reverse(name, args=[self.guide.slug])).status_code, 404)

        self.client.post(reverse('learning:guide-update', args=[self.guide.slug]), self.guide_data(title='Hacked title'))
        self.client.post(reverse('learning:guide-delete', args=[self.guide.slug]))
        self.client.post(reverse('learning:guide-submit', args=[self.guide.slug]))

        self.guide.refresh_from_db()
        self.assertEqual(self.guide.title, 'Recognising Dutch Architecture')
        self.assertEqual(self.guide.status, 'published')

    def test_owner_delete_requires_confirmation(self):
        self.client.force_login(self.creator)
        url = reverse('learning:guide-delete', args=[self.guide.slug])

        response = self.client.get(url)
        self.assertContains(response, 'Yes, delete it')
        self.assertTrue(Guide.objects.filter(pk=self.guide.pk).exists())

        response = self.client.post(url)
        self.assertRedirects(response, reverse('learning:creator-dashboard'))
        self.assertFalse(Guide.objects.filter(pk=self.guide.pk).exists())
        self.assertFalse(GuideSection.objects.exists())

    def test_edit_form_has_disabled_author_and_ignores_tampering(self):
        self.client.force_login(self.creator)
        url = reverse('learning:guide-update', args=[self.guide.slug])

        form = self.client.get(url).context['form']
        self.assertTrue(form.fields['author'].disabled)
        self.assertEqual(form['author'].value(), 'creator')

        self.client.post(url, self.guide_data(author='other_creator', status='published'))

        self.guide.refresh_from_db()
        self.assertEqual(self.guide.author, self.creator)

    def test_editing_published_guide_moves_it_back_to_draft(self):
        self.client.force_login(self.creator)

        self.client.post(
            reverse('learning:guide-update', args=[self.guide.slug]),
            self.guide_data(title='Recognising Dutch Architecture (revised)'),
        )

        self.guide.refresh_from_db()
        self.assertEqual(self.guide.status, 'draft')
        self.assertEqual(self.client.get(self.guide.get_absolute_url()).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(self.guide.get_absolute_url()).status_code, 404)


class GuideSectionTests(GuideTestCase):
    def setUp(self):
        super().setUp()
        self.guide = create_guide(self.creator, sections=2)
        self.other_guide = create_guide(self.other_creator, title='Other guide', sections=1)
        self.other_section = self.other_guide.sections.get()

    def section_data(self, **overrides):
        data = {
            'order': 3,
            'title': 'Roof styles',
            'body': 'Steep roofs with dark tiles are common.',
            'image_alt': '',
            'image_credit': '',
            'image_source_url': '',
        }
        data.update(overrides)
        return data

    def test_owner_can_add_section(self):
        self.client.force_login(self.creator)

        response = self.client.post(reverse('learning:section-create', args=[self.guide.slug]), self.section_data())

        self.assertRedirects(response, reverse('learning:section-list', args=[self.guide.slug]))
        self.assertEqual(self.guide.sections.count(), 3)

    def test_new_section_form_suggests_next_position(self):
        self.client.force_login(self.creator)

        form = self.client.get(reverse('learning:section-create', args=[self.guide.slug])).context['form']

        self.assertEqual(form['order'].value(), 3)

    def test_duplicate_order_is_rejected(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:section-create', args=[self.guide.slug]),
            self.section_data(order=1),
        )

        self.assertIn('order', response.context['form'].errors)
        self.assertEqual(self.guide.sections.count(), 2)

    def test_section_image_requires_alt_text_and_credit(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:section-create', args=[self.guide.slug]),
            self.section_data(image=png_upload()),
        )

        errors = response.context['form'].errors
        self.assertIn('image_alt', errors)
        self.assertIn('image_credit', errors)

    def test_cannot_add_section_to_another_creators_guide(self):
        self.client.force_login(self.creator)

        response = self.client.post(
            reverse('learning:section-create', args=[self.other_guide.slug]),
            self.section_data(),
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.other_guide.sections.count(), 1)

    def test_cannot_reach_another_guides_section_through_own_guide_url(self):
        self.client.force_login(self.creator)
        kwargs = {'slug': self.guide.slug, 'pk': self.other_section.pk}

        self.assertEqual(self.client.get(reverse('learning:section-update', kwargs=kwargs)).status_code, 404)
        self.client.post(reverse('learning:section-update', kwargs=kwargs), self.section_data(title='Hacked'))
        self.client.post(reverse('learning:section-delete', kwargs=kwargs))

        self.other_section.refresh_from_db()
        self.assertNotEqual(self.other_section.title, 'Hacked')

    def test_learner_cannot_manage_sections(self):
        self.client.force_login(self.learner)

        self.assertEqual(self.client.get(reverse('learning:section-list', args=[self.guide.slug])).status_code, 403)

    def test_section_delete_requires_confirmation(self):
        self.client.force_login(self.creator)
        section = self.guide.sections.first()
        url = reverse('learning:section-delete', args=[self.guide.slug, section.pk])

        self.assertContains(self.client.get(url), 'Yes, delete it')
        self.client.post(url)

        self.assertFalse(GuideSection.objects.filter(pk=section.pk).exists())

    def test_changing_sections_of_published_guide_returns_it_to_draft(self):
        self.guide.status = 'published'
        self.guide.save()
        self.client.force_login(self.creator)

        self.client.post(reverse('learning:section-create', args=[self.guide.slug]), self.section_data())

        self.guide.refresh_from_db()
        self.assertEqual(self.guide.status, 'draft')


class PublicationWorkflowTests(GuideTestCase):
    def submit(self, guide, user):
        self.client.force_login(user)
        return self.client.post(reverse('learning:guide-submit', args=[guide.slug]))

    def test_creator_can_submit_draft_for_review(self):
        guide = create_guide(self.creator)

        self.submit(guide, self.creator)

        guide.refresh_from_db()
        self.assertEqual(guide.status, 'pending')

    def test_guide_without_sections_cannot_be_submitted(self):
        guide = create_guide(self.creator, sections=0)

        self.submit(guide, self.creator)

        guide.refresh_from_db()
        self.assertEqual(guide.status, 'draft')

    def test_submit_requires_post(self):
        guide = create_guide(self.creator)
        self.client.force_login(self.creator)

        self.assertEqual(self.client.get(reverse('learning:guide-submit', args=[guide.slug])).status_code, 405)

    def test_creator_cannot_publish_or_review(self):
        guide = create_guide(self.creator, status='pending')
        self.client.force_login(self.creator)

        response = self.client.post(reverse('learning:guide-review', args=[guide.slug]), {'decision': 'approve'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get(reverse('learning:review-list')).status_code, 403)

        guide.refresh_from_db()
        self.assertEqual(guide.status, 'pending')

    def test_moderator_approves_pending_guide(self):
        guide = create_guide(self.creator, status='pending')
        self.client.force_login(self.moderator)

        self.client.post(reverse('learning:guide-review', args=[guide.slug]), {'decision': 'approve'})

        guide.refresh_from_db()
        self.assertEqual(guide.status, 'published')
        self.assertIsNotNone(guide.published_at)

    def test_moderator_rejects_with_note_and_creator_can_resubmit(self):
        guide = create_guide(self.creator, status='pending')
        self.client.force_login(self.moderator)
        self.client.post(
            reverse('learning:guide-review', args=[guide.slug]),
            {'decision': 'reject', 'moderation_note': 'Please add sources.'},
        )
        guide.refresh_from_db()
        self.assertEqual(guide.status, 'rejected')
        self.assertEqual(guide.moderation_note, 'Please add sources.')

        self.submit(guide, self.creator)

        guide.refresh_from_db()
        self.assertEqual(guide.status, 'pending')

    def test_only_pending_guides_can_be_approved(self):
        guide = create_guide(self.creator)

        with self.assertRaises(ValidationError):
            review_guide(guide, self.moderator, approve=True)

    def test_moderator_cannot_approve_own_guide(self):
        self.moderator.groups.add(Group.objects.get(name=CREATOR_GROUP))
        guide = create_guide(self.moderator, status='pending')

        with self.assertRaises(PermissionDenied):
            review_guide(guide, User.objects.get(pk=self.moderator.pk), approve=True)

    def test_admin_status_field_is_read_only(self):
        guide = create_guide(self.creator, status='draft')
        admin_user = create_user('admin', is_staff=True, is_superuser=True)
        self.client.force_login(admin_user)

        response = self.client.get(reverse('admin:learning_guide_change', args=[guide.pk]))

        self.assertNotContains(response, 'name="status"')
