"""Moderation workflow shared by guides and quizzes.

Draft → Pending review → Published or Rejected.

- Owners submit their own draft or rejected content for review.
- Any owner edit to non-draft content moves it back to Draft, so published
  content never changes without a moderator seeing it again.
- Only users with the model's publish permission approve or reject, and never
  their own content.

Each content type passes in its owner field, publish permission and a function
that lists content problems (e.g. "no questions yet"), so the rules live here once.
"""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import PublicationStatus

SUBMITTABLE_STATUSES = {PublicationStatus.DRAFT, PublicationStatus.REJECTED}


def _noun(obj):
    return obj._meta.verbose_name


def can_moderate(user, permission):
    return user.is_authenticated and user.has_perm(permission)


def visible_to(user, queryset, *, owner_field, permission):
    """Published items for everyone, plus own items, plus everything for moderators."""
    if can_moderate(user, permission):
        return queryset
    published = Q(status=PublicationStatus.PUBLISHED)
    if user.is_authenticated:
        return queryset.filter(published | Q(**{owner_field: user}))
    return queryset.filter(published)


def get_submission_problems(obj, content_problems):
    problems = []
    if obj.status not in SUBMITTABLE_STATUSES:
        problems.append(
            f'Only draft or rejected {_noun(obj)}s can be submitted '
            f'(this one is {obj.get_status_display().lower()}).'
        )
    return problems + list(content_problems(obj))


def submit_for_review(obj, user, *, owner_field, content_problems):
    if getattr(obj, f'{owner_field}_id') != user.pk:
        raise PermissionDenied(f'You can only submit your own {_noun(obj)}s.')
    problems = get_submission_problems(obj, content_problems)
    if problems:
        raise ValidationError(problems)
    obj.status = PublicationStatus.PENDING
    obj.save(update_fields=['status', 'updated_at'])
    return obj


def reset_to_draft_after_edit(obj, *, commit=True):
    """Apply the edit policy. Returns the previous status if it changed, else None."""
    if obj.status == PublicationStatus.DRAFT:
        return None
    previous = obj.status
    obj.status = PublicationStatus.DRAFT
    if commit:
        obj.save(update_fields=['status', 'updated_at'])
    return previous


@transaction.atomic
def review(obj, reviewer, *, approve, owner_field, permission, content_problems, note=None):
    noun = _noun(obj)
    if not can_moderate(reviewer, permission):
        raise PermissionDenied(f'You are not allowed to moderate {noun}s.')

    locked = type(obj).objects.select_for_update().get(pk=obj.pk)
    if getattr(locked, f'{owner_field}_id') == reviewer.pk:
        raise PermissionDenied(f'You cannot moderate your own {noun}.')

    if approve:
        if locked.status != PublicationStatus.PENDING:
            raise ValidationError(f'Only {noun}s that are pending review can be approved.')
        # Content may have been changed (e.g. in the admin) since it was submitted.
        problems = list(content_problems(locked))
        if problems:
            raise ValidationError(problems)
        locked.status = PublicationStatus.PUBLISHED
        locked.published_at = timezone.now()
    else:
        if locked.status not in (PublicationStatus.PENDING, PublicationStatus.PUBLISHED):
            raise ValidationError(f'Only pending or published {noun}s can be rejected.')
        locked.status = PublicationStatus.REJECTED

    if note is not None:
        locked.moderation_note = note.strip()
    locked.save(update_fields=['status', 'published_at', 'moderation_note', 'updated_at'])
    return locked
