from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

VERIFIED_CREATORS = 'Verified Creators'
MODERATORS = 'Moderators'

GROUP_PERMISSIONS = {
    VERIFIED_CREATORS: {
        'learning': [
            'view_category',
            'add_guide', 'change_guide', 'delete_guide', 'view_guide',
            'add_guidesection', 'change_guidesection', 'delete_guidesection', 'view_guidesection',
        ],
        'quizzes': [
            'add_quiz', 'change_quiz', 'delete_quiz', 'view_quiz',
            'add_question', 'change_question', 'delete_question', 'view_question',
            'add_choice', 'change_choice', 'delete_choice', 'view_choice',
        ],
        'geography': ['view_continent', 'view_country', 'view_city'],
    },
    MODERATORS: {
        'learning': [
            'view_category',
            'view_guide', 'change_guide', 'publish_guide',
            'view_guidesection',
        ],
        'quizzes': [
            'view_quiz', 'change_quiz', 'publish_quiz',
            'view_question', 'view_choice',
        ],
        'community': [
            'view_suggestion', 'change_suggestion', 'review_suggestion',
            'view_creatorapplication', 'change_creatorapplication', 'review_creatorapplication',
        ],
        'geography': ['view_continent', 'view_country', 'view_city'],
    },
}


class Command(BaseCommand):
    help = 'Create or synchronise the Verified Creators and Moderators groups and their permissions.'

    def handle(self, *args, **options):
        for group_name, apps_perms in GROUP_PERMISSIONS.items():
            permissions = []
            for app_label, codenames in apps_perms.items():
                found = Permission.objects.filter(content_type__app_label=app_label, codename__in=codenames)
                missing = set(codenames) - set(found.values_list('codename', flat=True))
                if missing:
                    raise CommandError(
                        f'Missing permissions in "{app_label}": {", ".join(sorted(missing))}. Run migrate first.'
                    )
                permissions.extend(found)

            group, created = Group.objects.get_or_create(name=group_name)
            group.permissions.set(permissions)
            action = 'Created' if created else 'Updated'
            self.stdout.write(self.style.SUCCESS(f'{action} "{group_name}" with {len(permissions)} permissions.'))
