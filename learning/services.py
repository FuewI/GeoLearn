"""Guide visibility and moderation workflow.

Draft → Pending review → Published or Rejected.

- Creators submit their own draft or rejected guides for review.
- Any owner edit to a non-draft guide (or its sections) moves it back to draft,
  so published content never changes without a moderator seeing it again.
- Only moderators (learning.publish_guide) approve or reject, never their own guides.
"""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from core.models import PublicationStatus

from .models import Guide

PUBLISH_PERMISSION = 'learning.publish_guide'
SUBMITTABLE_STATUSES = {PublicationStatus.DRAFT, PublicationStatus.REJECTED}


def published_guides():
    return Guide.objects.filter(status=PublicationStatus.PUBLISHED)


def visible_guides_for(user):
    """Published guides for everyone, plus own guides, plus everything for moderators."""
    if user.is_authenticated and user.has_perm(PUBLISH_PERMISSION):
        return Guide.objects.all()
    if user.is_authenticated:
        return Guide.objects.filter(Q(status=PublicationStatus.PUBLISHED) | Q(author=user))
    return published_guides()


def can_moderate_guides(user):
    return user.is_authenticated and user.has_perm(PUBLISH_PERMISSION)


def get_submission_problems(guide):
    problems = []
    if guide.status not in SUBMITTABLE_STATUSES:
        problems.append(f'Only draft or rejected guides can be submitted (this one is {guide.get_status_display().lower()}).')
    if not guide.sections.exists():
        problems.append('Add at least one section before submitting.')
    if not guide.categories.exists():
        problems.append('Choose at least one category before submitting.')
    return problems


def submit_guide_for_review(guide, user):
    if guide.author_id != user.pk:
        raise PermissionDenied('You can only submit your own guides.')
    problems = get_submission_problems(guide)
    if problems:
        raise ValidationError(problems)
    guide.status = PublicationStatus.PENDING
    guide.save(update_fields=['status', 'updated_at'])
    return guide


def reset_to_draft_after_edit(guide, *, commit=True):
    """Apply the edit policy. Returns the previous status if it changed, else None."""
    if guide.status == PublicationStatus.DRAFT:
        return None
    previous = guide.status
    guide.status = PublicationStatus.DRAFT
    if commit:
        guide.save(update_fields=['status', 'updated_at'])
    return previous


@transaction.atomic
def review_guide(guide, reviewer, *, approve, note=None):
    if not can_moderate_guides(reviewer):
        raise PermissionDenied('You are not allowed to moderate guides.')

    locked = Guide.objects.select_for_update().get(pk=guide.pk)
    if locked.author_id == reviewer.pk:
        raise PermissionDenied('You cannot moderate your own guide.')

    if approve:
        if locked.status != PublicationStatus.PENDING:
            raise ValidationError('Only guides that are pending review can be approved.')
        locked.status = PublicationStatus.PUBLISHED
        locked.published_at = timezone.now()
    else:
        if locked.status not in (PublicationStatus.PENDING, PublicationStatus.PUBLISHED):
            raise ValidationError('Only pending or published guides can be rejected.')
        locked.status = PublicationStatus.REJECTED

    if note is not None:
        locked.moderation_note = note.strip()
    locked.save(update_fields=['status', 'published_at', 'moderation_note', 'updated_at'])
    return locked
