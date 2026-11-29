from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from core.models import Difficulty, PublishableContent


class Quiz(PublishableContent):
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='quizzes',
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='quizzes/covers/', blank=True)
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


class QuestionType(models.TextChoices):
    SINGLE_CHOICE = 'single_choice', 'Single-answer multiple choice'
    TRUE_FALSE = 'true_false', 'True or false'


class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(
        max_length=30,
        choices=QuestionType.choices,
        default=QuestionType.SINGLE_CHOICE,
    )
    text = models.TextField()
    image = models.ImageField(upload_to='quizzes/questions/', blank=True)
    explanation = models.TextField(help_text='Shown to the player after answering.')
    points = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    order = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['quiz', 'order']
        constraints = [
            models.UniqueConstraint(fields=['quiz', 'order'], name='quizzes_question_unique_order'),
            models.CheckConstraint(
                condition=Q(points__gte=1, points__lte=100),
                name='quizzes_question_points_range',
            ),
        ]

    def __str__(self):
        return f'{self.quiz} — Q{self.order}'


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
