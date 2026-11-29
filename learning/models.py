from django.conf import settings
from django.db import models
from django.db.models import F

from core.models import Difficulty, PublishableContent


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Guide(PublishableContent):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='guides',
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    summary = models.CharField(max_length=300)
    cover_image = models.ImageField(upload_to='guides/covers/', blank=True)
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


class GuideSection(models.Model):
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=150, blank=True)
    body = models.TextField()
    image = models.ImageField(upload_to='guides/sections/', blank=True)
    image_alt = models.CharField('image alt text', max_length=150, blank=True)
    order = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['guide', 'order']
        constraints = [
            models.UniqueConstraint(fields=['guide', 'order'], name='learning_guidesection_unique_order'),
        ]

    def __str__(self):
        return f'{self.guide} — {self.order}. {self.title or "Section"}'
