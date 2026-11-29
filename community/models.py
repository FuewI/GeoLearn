from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class ReviewStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class ReviewableModel(TimeStampedModel):
    status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_%(class)ss',
    )
    review_note = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(status=ReviewStatus.PENDING, reviewed_at__isnull=True)
                    | (~Q(status=ReviewStatus.PENDING) & Q(reviewed_at__isnull=False))
                ),
                name='%(app_label)s_%(class)s_reviewed_at_matches_status',
            ),
        ]


class SuggestionType(models.TextChoices):
    NEW_GUIDE = 'new_guide', 'New guide idea'
    NEW_QUIZ = 'new_quiz', 'New quiz idea'
    CORRECTION = 'correction', 'Correction'
    GEOGRAPHY_DATA = 'geography_data', 'Geographical data'
    OTHER = 'other', 'Other'


class Suggestion(ReviewableModel):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='suggestions',
    )
    title = models.CharField(max_length=150)
    description = models.TextField()
    suggestion_type = models.CharField(
        max_length=30,
        choices=SuggestionType.choices,
        default=SuggestionType.OTHER,
    )

    class Meta(ReviewableModel.Meta):
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at'], name='community_sugg_status_idx'),
        ]
        permissions = [
            ('review_suggestion', 'Can approve or reject suggestions'),
        ]

    def __str__(self):
        return self.title


class CreatorApplication(ReviewableModel):
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='creator_applications',
    )
    motivation = models.TextField(validators=[MinLengthValidator(100)])
    portfolio_url = models.URLField(blank=True)

    class Meta(ReviewableModel.Meta):
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at'], name='community_app_status_idx'),
        ]
        constraints = ReviewableModel.Meta.constraints + [
            models.UniqueConstraint(
                fields=['applicant'],
                condition=Q(status=ReviewStatus.PENDING),
                name='community_creatorapplication_one_pending_per_user',
                violation_error_message='You already have a pending creator application.',
            ),
        ]
        permissions = [
            ('review_creatorapplication', 'Can approve or reject creator applications'),
        ]

    def __str__(self):
        return f'{self.applicant} ({self.get_status_display()})'
