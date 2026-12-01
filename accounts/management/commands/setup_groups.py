from django.core.management.base import BaseCommand, CommandError

from accounts.roles import MissingPermissionsError, ensure_role_groups


class Command(BaseCommand):
    help = 'Create or re-synchronise the Creator and Moderator groups and their permissions.'

    def handle(self, *args, **options):
        try:
            groups = ensure_role_groups()
        except MissingPermissionsError as exc:
            raise CommandError(f'{exc}. Run "python manage.py migrate" first.') from exc

        for name, group in groups.items():
            count = group.permissions.count()
            self.stdout.write(self.style.SUCCESS(f'"{name}" synchronised with {count} permissions.'))
