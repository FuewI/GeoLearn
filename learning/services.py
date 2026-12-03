"""Guide visibility and moderation, built on the shared workflow in core.moderation."""
from core import moderation
from core.models import PublicationStatus

from .models import Guide

PUBLISH_PERMISSION = 'learning.publish_guide'
OWNER_FIELD = 'author'


def published_guides():
    return Guide.objects.filter(status=PublicationStatus.PUBLISHED)


def visible_guides_for(user):
    return moderation.visible_to(user, Guide.objects.all(), owner_field=OWNER_FIELD, permission=PUBLISH_PERMISSION)


def can_moderate_guides(user):
    return moderation.can_moderate(user, PUBLISH_PERMISSION)


def get_content_problems(guide):
    problems = []
    if not guide.sections.exists():
        problems.append('Add at least one section before submitting.')
    if not guide.categories.exists():
        problems.append('Choose at least one category before submitting.')
    return problems


def get_submission_problems(guide):
    return moderation.get_submission_problems(guide, get_content_problems)


def submit_guide_for_review(guide, user):
    return moderation.submit_for_review(guide, user, owner_field=OWNER_FIELD, content_problems=get_content_problems)


reset_to_draft_after_edit = moderation.reset_to_draft_after_edit


def review_guide(guide, reviewer, *, approve, note=None):
    return moderation.review(
        guide,
        reviewer,
        approve=approve,
        note=note,
        owner_field=OWNER_FIELD,
        permission=PUBLISH_PERMISSION,
        content_problems=get_content_problems,
    )
