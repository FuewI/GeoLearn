"""Business rules for creator applications.

Every approval or rejection, whether from the moderation pages or Django Admin,
goes through `review_creator_application`, so application status and Creator
group membership always change together in one transaction.
"""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.roles import CREATOR_GROUP, get_role_group

from .models import CreatorApplication, ReviewStatus

REVIEW_PERMISSION = 'community.review_creatorapplication'


def get_application_block_reason(user):
    """Return why `user` may not apply right now, or None if they may."""
    if user.is_creator:
        return 'You already have creator permissions.'
    if user.creator_applications.filter(status=ReviewStatus.PENDING).exists():
        return 'You already have a pending creator application. A moderator will review it soon.'
    return None


def can_review_applications(user):
    return user.is_authenticated and user.has_perm(REVIEW_PERMISSION)


@transaction.atomic
def review_creator_application(application, reviewer, *, approve, note=None):
    if not can_review_applications(reviewer):
        raise PermissionDenied('You are not allowed to review creator applications.')

    # Lock the row so two moderators cannot review the same application at once.
    locked = CreatorApplication.objects.select_for_update().get(pk=application.pk)

    if locked.applicant_id == reviewer.pk:
        raise PermissionDenied('You cannot review your own application.')
    if locked.status != ReviewStatus.PENDING:
        raise ValidationError('This application has already been reviewed.')

    locked.status = ReviewStatus.APPROVED if approve else ReviewStatus.REJECTED
    locked.reviewed_by = reviewer
    locked.reviewed_at = timezone.now()
    if note is not None:
        locked.review_note = note.strip()
    locked.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'review_note', 'updated_at'])

    if approve:
        locked.applicant.groups.add(get_role_group(CREATOR_GROUP))

    return locked
