from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse

from core.models import Difficulty, ImageCreditFields, PublishableContent
from core.utils import unique_slug
from core.validators import content_image_validators

MIN_CHOICES = 2
MAX_CHOICES = 4
MAX_POINTS = 100


class Quiz(ImageCreditFields, PublishableContent):
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='quizzes',
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField()
    cover_image = models.ImageField(
        upload_to='quizzes/covers/',
        blank=True,
        validators=content_image_validators(),
    )
    difficulty = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.BEGINNER,
    )
    guide = models.ForeignKey(
        'learning.Guide',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quizzes',
    )
    countries = models.ManyToManyField('geography.Country', blank=True, related_name='quizzes')
    categories = models.ManyToManyField('learning.Category', related_name='quizzes')

    class Meta(PublishableContent.Meta):
        ordering = [F('published_at').desc(nulls_last=True), '-created_at']
        verbose_name_plural = 'quizzes'
        indexes = [
            models.Index(fields=['status', '-published_at'], name='quizzes_quiz_status_pub_idx'),
        ]
        permissions = [
            ('publish_quiz', 'Can approve, reject or unpublish quizzes'),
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
            self.slug = unique_slug(Quiz, self.title, exclude_pk=self.pk, fallback='quiz')
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('quizzes:quiz-detail', kwargs={'slug': self.slug})


class QuestionType(models.TextChoices):
    """How a question is answered.

    Flag, architecture, language or capital questions are not separate types:
    they are all single-choice questions, with or without an image, linked to
    the quiz's categories. True/false reuses the same choice table with two choices.
    """

    SINGLE_CHOICE = 'single_choice', 'Multiple choice (one correct answer)'
    TRUE_FALSE = 'true_false', 'True or false'


class Question(ImageCreditFields):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(
        max_length=30,
        choices=QuestionType.choices,
        default=QuestionType.SINGLE_CHOICE,
    )
    text = models.TextField()
    image = models.ImageField(
        upload_to='quizzes/questions/',
        blank=True,
        validators=content_image_validators(),
    )
    image_alt = models.CharField('image alt text', max_length=150, blank=True)
    explanation = models.TextField(help_text='Shown to the player after answering.')
    points = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_POINTS)],
    )
    order = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['quiz', 'order']
        constraints = [
            models.UniqueConstraint(fields=['quiz', 'order'], name='quizzes_question_unique_order'),
            models.CheckConstraint(
                condition=Q(points__gte=1, points__lte=MAX_POINTS),
                name='quizzes_question_points_range',
            ),
            models.CheckConstraint(condition=Q(order__gte=1), name='quizzes_question_order_positive'),
        ]

    def __str__(self):
        return f'{self.quiz} — Q{self.order}'

    @property
    def is_true_false(self):
        return self.question_type == QuestionType.TRUE_FALSE

    @property
    def allowed_choice_range(self):
        """(minimum, maximum) number of answer choices for this question type."""
        if self.is_true_false:
            return 2, 2
        return MIN_CHOICES, MAX_CHOICES

    def clean(self):
        super().clean()
        if self.image:
            errors = {}
            if not self.image_alt:
                errors['image_alt'] = 'Describe the image for players who cannot see it (without giving away the answer).'
            if not self.image_credit:
                errors['image_credit'] = 'Credit the author and licence of the image ("Own work" is fine).'
            if errors:
                raise ValidationError(errors)


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    text = models.CharField(max_length=255, blank=True)
    image = models.ImageField(upload_to='quizzes/choices/', blank=True)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['question', 'order']
        constraints = [
            models.UniqueConstraint(fields=['question', 'order'], name='quizzes_choice_unique_order'),
            models.UniqueConstraint(
                fields=['question'],
                condition=Q(is_correct=True),
                name='quizzes_choice_one_correct_per_question',
                violation_error_message='A question can have only one correct choice.',
            ),
            models.CheckConstraint(
                condition=~Q(text='') | ~Q(image=''),
                name='quizzes_choice_has_text_or_image',
                violation_error_message='A choice needs text, an image, or both.',
            ),
        ]

    def __str__(self):
        return self.text or f'Image choice #{self.order}'
