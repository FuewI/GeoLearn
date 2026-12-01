"""Role definitions backed by Django's built-in Group and Permission models.

Learners are ordinary users with no group. Creators and moderators are groups
whose permissions are defined here, so every environment gets identical roles
after `migrate` (see AccountsConfig.ready) or `manage.py setup_groups`.
"""
from django.contrib.auth.models import Group, Permission
from django.db import DEFAULT_DB_ALIAS

CREATOR_GROUP = 'Creator'
MODERATOR_GROUP = 'Moderator'

_GEOGRAPHY_READ = (
    'geography.view_continent',
    'geography.view_country',
    'geography.view_city',
)

ROLE_PERMISSIONS = {
    CREATOR_GROUP: (
        'learning.view_category',
        'learning.add_guide',
        'learning.change_guide',
        'learning.delete_guide',
        'learning.view_guide',
        'learning.add_guidesection',
        'learning.change_guidesection',
        'learning.delete_guidesection',
        'learning.view_guidesection',
        'quizzes.add_quiz',
        'quizzes.change_quiz',
        'quizzes.delete_quiz',
        'quizzes.view_quiz',
        'quizzes.add_question',
        'quizzes.change_question',
        'quizzes.delete_question',
        'quizzes.view_question',
        'quizzes.add_choice',
        'quizzes.change_choice',
        'quizzes.delete_choice',
        'quizzes.view_choice',
        *_GEOGRAPHY_READ,
    ),
    MODERATOR_GROUP: (
        'learning.view_category',
        'learning.view_guide',
        'learning.change_guide',
        'learning.publish_guide',
        'learning.view_guidesection',
        'quizzes.view_quiz',
        'quizzes.change_quiz',
        'quizzes.publish_quiz',
        'quizzes.view_question',
        'quizzes.view_choice',
        'community.view_suggestion',
        'community.change_suggestion',
        'community.review_suggestion',
        'community.view_creatorapplication',
        'community.change_creatorapplication',
        'community.review_creatorapplication',
        *_GEOGRAPHY_READ,
    ),
}


class MissingPermissionsError(Exception):
    def __init__(self, missing):
        self.missing = sorted(missing)
        super().__init__('Missing permissions: ' + ', '.join(self.missing))


def ensure_role_groups(using=DEFAULT_DB_ALIAS):
    """Create the role groups and set their permissions exactly. Safe to run repeatedly."""
    labels = {label for perms in ROLE_PERMISSIONS.values() for label in perms}
    app_labels = {label.split('.', 1)[0] for label in labels}
    available = {
        f'{app_label}.{codename}': pk
        for pk, app_label, codename in Permission.objects.using(using)
        .filter(content_type__app_label__in=app_labels)
        .values_list('pk', 'content_type__app_label', 'codename')
    }
    missing = labels - available.keys()
    if missing:
        raise MissingPermissionsError(missing)

    groups = {}
    for group_name, perms in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.using(using).get_or_create(name=group_name)
        group.permissions.set([available[label] for label in perms])
        groups[group_name] = group
    return groups


def get_role_group(name):
    try:
        return Group.objects.get(name=name)
    except Group.DoesNotExist:
        return ensure_role_groups()[name]
