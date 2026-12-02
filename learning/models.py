from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse

from core.models import Difficulty, ImageCreditFields, PublishableContent
from core.utils import unique_slug
from core.validators import CONTENT_IMAGE_MAX_MB, MaxFileSizeValidator


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('learning:category-detail', kwargs={'slug': self.slug})


class Guide(ImageCreditFields, PublishableContent):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='guides',
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    summary = models.CharField(max_length=300)
    cover_image = models.ImageField(
        upload_to='guides/covers/',
        blank=True,
        validators=[MaxFileSizeValidator(CONTENT_IMAGE_MAX_MB)],
    )
    difficulty = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.BEGINNER,
    )
    countries = models.ManyToManyField('geography.Country', blank=True, related_name='guides')
    categories = models.ManyToManyField(Category, related_name='guides')

    class Meta(PublishableContent.Meta):
        ordering = [F('published_at').desc(nulls_last=True), '-created_at']
        indexes = [
            models.Index(fields=['status', '-published_at'], name='learning_guide_status_pub_idx'),
        ]
        permissions = [
            ('publish_guide', 'Can approve, reject or unpublish guides'),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.cover_image and not self.image_credit:
            raise ValidationError({
                'image_credit': 'Credit the author and licence of the cover image ("Own work" is fine).',
            })

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Guide, self.title, exclude_pk=self.pk, fallback='guide')
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('learning:guide-detail', kwargs={'slug': self.slug})


class GuideSection(ImageCreditFields):
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=150, blank=True)
    body = models.TextField()
    image = models.ImageField(
        upload_to='guides/sections/',
        blank=True,
        validators=[MaxFileSizeValidator(CONTENT_IMAGE_MAX_MB)],
    )
    image_alt = models.CharField('image alt text', max_length=150, blank=True)
    order = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['guide', 'order']
        constraints = [
            models.UniqueConstraint(fields=['guide', 'order'], name='learning_guidesection_unique_order'),
            models.CheckConstraint(condition=Q(order__gte=1), name='learning_guidesection_order_positive'),
        ]

    def __str__(self):
        return f'{self.guide} — {self.order}. {self.title or "Section"}'

    def clean(self):
        super().clean()
        if self.image:
            errors = {}
            if not self.image_alt:
                errors['image_alt'] = 'Describe the image for readers who cannot see it.'
            if not self.image_credit:
                errors['image_credit'] = 'Credit the author and licence of the image ("Own work" is fine).'
            if errors:
                raise ValidationError(errors)
