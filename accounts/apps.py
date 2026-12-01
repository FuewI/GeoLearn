from django.apps import AppConfig
from django.db import DEFAULT_DB_ALIAS
from django.db.models.signals import post_migrate


def sync_role_groups(sender, using=DEFAULT_DB_ALIAS, **kwargs):
    from .roles import MissingPermissionsError, ensure_role_groups

    try:
        ensure_role_groups(using=using)
    except MissingPermissionsError:
        # post_migrate fires once per app; permissions of apps later in
        # INSTALLED_APPS do not exist yet, so a later call completes the sync.
        pass


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        post_migrate.connect(sync_role_groups, dispatch_uid='accounts.sync_role_groups')
