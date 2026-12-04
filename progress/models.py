from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class AttemptStatus(models.TextChoices):
    IN_PROGRESS = 'in_progress', 'In progress'
    COMPLETED = 'completed', 'Completed'


class QuizAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts',
    )
    # PROTECT: a quiz that has been played is archived, never hard-deleted.
    quiz = models.ForeignKey('quizzes.Quiz', on_delete=models.PROTECT, related_name='attempts')
    status = models.CharField(
        max_length=20,
        choices=AttemptStatus.choices,
        default=AttemptStatus.IN_PROGRESS,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    # Frozen at completion so later edits to the quiz don't rewrite history.
    score = models.PositiveIntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', '-started_at'], name='progress_attempt_user_idx'),
            models.Index(fields=['quiz', 'status', '-score'], name='progress_attempt_board_idx'),
            models.Index(fields=['user', 'status', '-completed_at'], name='progress_attempt_history_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(status=AttemptStatus.COMPLETED, completed_at__isnull=False)
                    | Q(status=AttemptStatus.IN_PROGRESS, completed_at__isnull=True)
                ),
                name='progress_attempt_completed_at_matches_status',
            ),
            models.CheckConstraint(
                condition=Q(score__lte=F('max_score')),
                name='progress_attempt_score_lte_max',
            ),
            models.CheckConstraint(
                condition=Q(completed_at__isnull=True) | Q(completed_at__gte=F('started_at')),
                name='progress_attempt_completed_after_start',
            ),
            models.UniqueConstraint(
                fields=['user', 'quiz'],
                condition=Q(status=AttemptStatus.IN_PROGRESS),
                name='progress_attempt_one_open_per_user_quiz',
                violation_error_message='You already have an unfinished attempt at this quiz.',
            ),
        ]

    def __str__(self):
        return f'{self.user} — {self.quiz} ({self.get_status_display()})'

    @property
    def is_completed(self):
        return self.status == AttemptStatus.COMPLETED

    @property
    def duration(self):
        if self.completed_at is None:
            return None
        return self.completed_at - self.started_at

    @property
    def percentage(self):
        if not self.max_score:
            return 0
        return round(self.score * 100 / self.max_score)


class UserAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    # Live references; nulled if the creator later deletes the question/choice.
    question = models.ForeignKey(
        'quizzes.Question',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_answers',
    )
    selected_choice = models.ForeignKey(
        'quizzes.Choice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_answers',
    )
    # Snapshot of what the player saw and earned, preserved permanently, so
    # results stay readable after the question is edited or deleted.
    question_order = models.PositiveSmallIntegerField(default=0)
    question_text = models.TextField()
    selected_choice_text = models.CharField(max_length=255, blank=True)
    correct_choice_text = models.CharField(max_length=255, blank=True)
    explanation = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)
    points_awarded = models.PositiveSmallIntegerField(default=0)
    max_points = models.PositiveSmallIntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['attempt', 'answered_at', 'id']
        constraints = [
            models.UniqueConstraint(fields=['attempt', 'question'], name='progress_answer_unique_per_attempt'),
            models.CheckConstraint(
                condition=Q(is_correct=True) | Q(points_awarded=0),
                name='progress_answer_no_points_if_wrong',
            ),
            models.CheckConstraint(
                condition=Q(points_awarded__lte=F('max_points')),
                name='progress_answer_points_lte_max',
            ),
        ]

    def __str__(self):
        return f'{self.attempt} — {self.question_text[:40]}'

    def clean(self):
        super().clean()
        if self.question_id and self.selected_choice_id:
            if self.selected_choice.question_id != self.question_id:
                raise ValidationError({'selected_choice': 'This choice does not belong to the question.'})
        if self.question_id and self.attempt_id:
            if self.question.quiz_id != self.attempt.quiz_id:
                raise ValidationError({'question': 'This question does not belong to the attempted quiz.'})
