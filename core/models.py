from django.db import models
from django.db.models import Q
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ImageCreditFields(models.Model):
    """Source and licence information for an educational image."""

    image_credit = models.CharField(
        max_length=255,
        blank=True,
        help_text='Author and licence, e.g. "Photo: Jane Doe, CC BY-SA 4.0" or "Own work".',
    )
    image_source_url = models.URLField(
        'image source',
        blank=True,
        help_text='Link to the original image, if it comes from another website.',
    )

    class Meta:
        abstract = True


class PublicationStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PENDING = 'pending', 'Pending review'
    PUBLISHED = 'published', 'Published'
    REJECTED = 'rejected', 'Rejected'
    ARCHIVED = 'archived', 'Archived'


class Difficulty(models.TextChoices):
    BEGINNER = 'beginner', 'Beginner'
    INTERMEDIATE = 'intermediate', 'Intermediate'
    ADVANCED = 'advanced', 'Advanced'


class PublishableContent(TimeStampedModel):
    """Shared moderation/publication workflow for guides and quizzes."""

    status = models.CharField(
        max_length=20,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
    )
    moderation_note = models.TextField(
        blank=True,
        help_text='Feedback from a moderator, visible to the author.',
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=~Q(status=PublicationStatus.PUBLISHED) | Q(published_at__isnull=False),
                name='%(app_label)s_%(class)s_published_has_date',
            ),
        ]

    @property
    def is_published(self):
        return self.status == PublicationStatus.PUBLISHED

    def _stamp_publication(self):
        if self.is_published and self.published_at is None:
            self.published_at = timezone.now()

    def clean(self):
        super().clean()
        self._stamp_publication()

    def save(self, *args, **kwargs):
        self._stamp_publication()
        super().save(*args, **kwargs)
