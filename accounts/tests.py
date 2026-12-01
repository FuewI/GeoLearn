from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from accounts.roles import CREATOR_GROUP, MODERATOR_GROUP, ROLE_PERMISSIONS

User = get_user_model()
PASSWORD = 'Str0ng-Atlas-Passw0rd!'


def create_user(username, **extra):
    return User.objects.create_user(username, f'{username}@example.com', PASSWORD, **extra)


class RegistrationTests(TestCase):
    def register(self, **overrides):
        data = {
            'username': 'explorer',
            'email': 'explorer@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD,
        }
        data.update(overrides)
        return self.client.post(reverse('accounts:register'), data)

    def test_successful_registration_creates_learner_and_logs_in(self):
        response = self.register()

        self.assertRedirects(response, reverse('core:home'))
        user = User.objects.get(username='explorer')
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)
        self.assertEqual(user.role_labels, ['Learner'])

    def test_email_is_stored_in_lowercase(self):
        self.register(email='Explorer@Example.COM')

        self.assertEqual(User.objects.get(username='explorer').email, 'explorer@example.com')

    def test_mismatched_passwords_are_rejected(self):
        response = self.register(password2='Different-Passw0rd!')

        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_weak_password_is_rejected(self):
        response = self.register(password1='password', password2='password')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_duplicate_username_is_rejected_case_insensitively(self):
        create_user('Explorer')

        response = self.register(username='explorer', email='other@example.com')

        self.assertIn('username', response.context['form'].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_email_is_rejected_case_insensitively(self):
        create_user('existing')

        response = self.register(email='EXISTING@example.com')

        self.assertIn('email', response.context['form'].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_privilege_fields_in_registration_post_are_ignored(self):
        creator_group = Group.objects.get(name=CREATOR_GROUP)

        self.register(is_staff='on', is_superuser='on', groups=[creator_group.pk])

        user = User.objects.get(username='explorer')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.groups.exists())

    def test_authenticated_user_is_redirected_away_from_registration(self):
        self.client.force_login(create_user('explorer'))

        response = self.client.get(reverse('accounts:register'))

        self.assertRedirects(response, reverse('core:home'))


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = create_user('explorer')

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse('accounts:login'),
            {'username': 'explorer', 'password': PASSWORD},
        )

        self.assertRedirects(response, reverse('core:home'))
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)

    def test_login_with_wrong_password_shows_error(self):
        response = self.client.post(
            reverse('accounts:login'),
            {'username': 'explorer', 'password': 'wrong-password'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].non_field_errors())
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_ignores_external_next_url(self):
        response = self.client.post(
            reverse('accounts:login') + '?next=https://evil.example.com/',
            {'username': 'explorer', 'password': PASSWORD, 'next': 'https://evil.example.com/'},
        )

        self.assertRedirects(response, reverse('core:home'))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)

        response = self.client.post(reverse('accounts:logout'))

        self.assertRedirects(response, reverse('core:home'))
        self.assertNotIn(SESSION_KEY, self.client.session)


class ProfileTests(TestCase):
    def setUp(self):
        self.owner = create_user('owner')
        self.other = create_user('other')

    def edit_data(self, **overrides):
        data = {
            'first_name': 'Ada',
            'last_name': 'Mapper',
            'email': 'owner@example.com',
            'bio': 'I love maps.',
            'home_country': '',
        }
        data.update(overrides)
        return data

    def test_private_pages_require_login(self):
        for name in ('accounts:profile-edit', 'accounts:my-profile'):
            url = reverse(name)
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_owner_can_update_their_profile(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse('accounts:profile-edit'), self.edit_data())

        self.assertRedirects(response, reverse('accounts:profile-detail', args=['owner']))
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.bio, 'I love maps.')
        self.assertEqual(self.owner.first_name, 'Ada')

    def test_profile_edit_only_changes_the_logged_in_user(self):
        self.client.force_login(self.other)

        self.client.post(
            reverse('accounts:profile-edit'),
            self.edit_data(email='other@example.com', bio='Edited by other', pk=self.owner.pk),
        )

        self.owner.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.owner.bio, '')
        self.assertEqual(self.other.bio, 'Edited by other')

    def test_read_only_and_privilege_fields_cannot_be_tampered_with(self):
        original_joined = self.owner.date_joined
        self.client.force_login(self.owner)

        self.client.post(
            reverse('accounts:profile-edit'),
            self.edit_data(
                username='hacker',
                date_joined='2000-01-01 00:00:00',
                member_since='1 January 2000',
                is_staff='on',
                is_superuser='on',
            ),
        )

        self.owner.refresh_from_db()
        self.assertEqual(self.owner.username, 'owner')
        self.assertEqual(self.owner.date_joined, original_joined)
        self.assertFalse(self.owner.is_staff)
        self.assertFalse(self.owner.is_superuser)

    def test_cannot_take_another_users_email(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse('accounts:profile-edit'), self.edit_data(email='OTHER@example.com'))

        self.assertIn('email', response.context['form'].errors)

    def test_email_is_only_visible_to_the_owner(self):
        url = reverse('accounts:profile-detail', args=['owner'])

        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(url), 'owner@example.com')

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), 'owner@example.com')


class RoleGroupTests(TestCase):
    def test_role_groups_exist_after_migrations_with_exact_permissions(self):
        for group_name, expected in ROLE_PERMISSIONS.items():
            group = Group.objects.get(name=group_name)
            actual = {
                f'{app_label}.{codename}'
                for app_label, codename in group.permissions.values_list('content_type__app_label', 'codename')
            }
            self.assertEqual(actual, set(expected), group_name)

    def test_roles_have_distinct_permissions(self):
        creator = create_user('creator')
        creator.groups.add(Group.objects.get(name=CREATOR_GROUP))
        moderator = create_user('moderator')
        moderator.groups.add(Group.objects.get(name=MODERATOR_GROUP))
        learner = create_user('learner')

        creator = User.objects.get(pk=creator.pk)
        moderator = User.objects.get(pk=moderator.pk)

        self.assertTrue(creator.has_perm('learning.add_guide'))
        self.assertFalse(creator.has_perm('community.review_creatorapplication'))
        self.assertTrue(moderator.has_perm('community.review_creatorapplication'))
        self.assertFalse(moderator.has_perm('learning.add_guide'))
        self.assertFalse(learner.has_perm('learning.add_guide'))
        self.assertEqual(creator.role_labels, ['Creator'])
        self.assertEqual(moderator.role_labels, ['Moderator'])
