"""Quiz gameplay, scoring and learning statistics.

Rules
- Only published quizzes with valid content can be started.
- A user has at most one unfinished attempt per quiz (database constraint);
  starting again resumes it. Completed quizzes are replayed with a new attempt.
- Questions are played in order. The current question is always "the first
  question not answered yet", worked out on the server, so URLs cannot skip.
- Correctness and points are decided here from the stored choice, never from
  submitted data. Each answer copies what the player saw into UserAnswer, so
  results survive later edits to the quiz.
- Scoring: a correct answer earns the question's points, a wrong one earns 0.
- Statistics and the leaderboard use completed attempts only and are always
  calculated from stored answers, never kept as separate counters.
"""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, OuterRef, Q, Sum, Window
from django.db.models.functions import Rank
from django.utils import timezone

from learning.models import Category
from quizzes.services import get_content_problems

from .models import AttemptStatus, QuizAttempt, UserAnswer

COMPLETED = AttemptStatus.COMPLETED
IN_PROGRESS = AttemptStatus.IN_PROGRESS
NEEDS_IMPROVEMENT_BELOW = 0.7


class GameplayError(Exception):
    """A rule was broken; the message is safe to show to the player."""


# Scoring ---------------------------------------------------------------------

def score_answer(question, choice):
    """Points for choosing `choice`: the question's value if correct, otherwise 0."""
    return question.points if choice.is_correct else 0


def accuracy(correct, answered):
    """Share of correct answers between 0 and 1, or None when nothing was answered."""
    return correct / answered if answered else None


# Starting and playing --------------------------------------------------------

def get_play_problems(quiz):
    if not quiz.is_published:
        return ['This quiz is not available to play.']
    if get_content_problems(quiz):
        return ['This quiz cannot be played right now.']
    return []


def find_open_attempt(user, quiz):
    return QuizAttempt.objects.filter(user=user, quiz=quiz, status=IN_PROGRESS).first()


def start_attempt(user, quiz):
    """Return (attempt, created). An unfinished attempt is resumed instead of duplicated."""
    problems = get_play_problems(quiz)
    if problems:
        raise GameplayError(problems[0])
    existing = find_open_attempt(user, quiz)
    if existing:
        return existing, False
    max_score = quiz.questions.aggregate(total=Sum('points'))['total'] or 0
    try:
        with transaction.atomic():
            return QuizAttempt.objects.create(user=user, quiz=quiz, max_score=max_score), True
    except IntegrityError:
        # A double-clicked Start button raced us; the constraint kept one attempt.
        return find_open_attempt(user, quiz), False


def remaining_questions(attempt):
    # Exclude via the reverse relation, not NOT IN (...): answers whose question
    # was deleted hold NULL, which would make NOT IN match nothing.
    return attempt.quiz.questions.exclude(user_answers__attempt=attempt).order_by('order')


def current_question(attempt):
    return remaining_questions(attempt).first()


def get_progress(attempt):
    answered = attempt.answers.count()
    total = answered + remaining_questions(attempt).count()
    return {'answered': answered, 'total': total, 'number': min(answered + 1, total)}


def _recalculate(attempt):
    """Score from stored answers; maximum from answered questions plus those still to come."""
    answered = attempt.answers.aggregate(score=Sum('points_awarded'), maximum=Sum('max_points'))
    attempt.score = answered['score'] or 0
    attempt.max_score = answered['maximum'] or 0
    if attempt.status == IN_PROGRESS:
        attempt.max_score += remaining_questions(attempt).aggregate(total=Sum('points'))['total'] or 0


@transaction.atomic
def complete_attempt(attempt):
    """Finish an attempt. Safe to call repeatedly: a completed attempt is returned unchanged."""
    locked = QuizAttempt.objects.select_for_update().get(pk=attempt.pk)
    if locked.status == COMPLETED:
        return locked
    locked.status = COMPLETED
    locked.completed_at = timezone.now()
    _recalculate(locked)
    locked.save(update_fields=['status', 'completed_at', 'score', 'max_score'])
    return locked


@transaction.atomic
def submit_answer(attempt, user, *, question_id, choice_id):
    """Record the answer to the current question and return the UserAnswer.

    The attempt row is locked for the whole operation, so two simultaneous
    submissions are handled one after the other: the second one finds the
    question already answered (and the unique constraint is the last line of defence).
    """
    locked = QuizAttempt.objects.select_for_update().select_related('quiz').get(pk=attempt.pk)
    if locked.user_id != user.pk:
        raise GameplayError('This is not your quiz attempt.')
    if locked.status != IN_PROGRESS:
        raise GameplayError('This attempt is already finished, so no more answers can be submitted.')
    if not locked.quiz.is_published:
        raise GameplayError('This quiz is being updated. Please continue once it is published again.')

    question = current_question(locked)
    if question is None:
        complete_attempt(locked)
        raise GameplayError('All questions have already been answered.')
    if question.pk != question_id:
        raise GameplayError('That question has already been answered or is not the current question.')

    choices = list(question.choices.all())
    choice = next((option for option in choices if option.pk == choice_id), None)
    if choice is None:
        raise GameplayError('Choose one of the answers shown for this question.')
    correct = next((option for option in choices if option.is_correct), None)

    points = score_answer(question, choice)
    answer = UserAnswer.objects.create(
        attempt=locked,
        question=question,
        selected_choice=choice,
        question_order=question.order,
        question_text=question.text,
        selected_choice_text=choice.text,
        correct_choice_text=correct.text if correct else '',
        explanation=question.explanation,
        is_correct=choice.is_correct,
        points_awarded=points,
        max_points=question.points,
    )

    _recalculate(locked)
    locked.save(update_fields=['score', 'max_score'])
    if current_question(locked) is None:
        complete_attempt(locked)
    return answer


# Results and statistics ------------------------------------------------------

def with_answer_counts(attempts):
    return attempts.annotate(
        answer_count=Count('answers', distinct=True),
        correct_count=Count('answers', filter=Q(answers__is_correct=True), distinct=True),
    )


def completed_attempts_for(user):
    return QuizAttempt.objects.filter(user=user, status=COMPLETED)


def get_user_stats(user):
    totals = UserAnswer.objects.filter(attempt__user=user, attempt__status=COMPLETED).aggregate(
        answered=Count('id'),
        correct=Count('id', filter=Q(is_correct=True)),
        points=Sum('points_awarded'),
    )
    attempts = completed_attempts_for(user).aggregate(
        completed=Count('id'),
        quizzes=Count('quiz', distinct=True),
    )
    return {
        'completed_attempts': attempts['completed'],
        'distinct_quizzes': attempts['quizzes'],
        'answered': totals['answered'],
        'correct': totals['correct'],
        'incorrect': totals['answered'] - totals['correct'],
        'points': totals['points'] or 0,
        'accuracy': accuracy(totals['correct'], totals['answered']),
    }


def get_category_performance(user):
    """Answered and correct counts per category, from the user's completed attempts."""
    played = Q(quizzes__attempts__user=user, quizzes__attempts__status=COMPLETED)
    categories = (
        Category.objects
        .annotate(
            answered=Count('quizzes__attempts__answers', filter=played),
            correct=Count(
                'quizzes__attempts__answers',
                filter=played & Q(quizzes__attempts__answers__is_correct=True),
            ),
        )
        .filter(answered__gt=0)
    )
    rows = [
        {'category': category, 'answered': category.answered, 'correct': category.correct,
         'accuracy': accuracy(category.correct, category.answered)}
        for category in categories
    ]
    best = sorted(rows, key=lambda row: (-row['accuracy'], -row['answered'], row['category'].name))
    weakest = sorted(
        (row for row in rows if row['accuracy'] < NEEDS_IMPROVEMENT_BELOW),
        key=lambda row: (row['accuracy'], -row['answered'], row['category'].name),
    )
    return {'best': best[:3], 'needs_improvement': weakest[:3]}


def best_attempts():
    """Each user's single best completed attempt per quiz (ties go to the earliest)."""
    better = QuizAttempt.objects.filter(
        user=OuterRef('user'),
        quiz=OuterRef('quiz'),
        status=COMPLETED,
    ).filter(
        Q(score__gt=OuterRef('score')) | Q(score=OuterRef('score'), pk__lt=OuterRef('pk'))
    )
    return QuizAttempt.objects.filter(status=COMPLETED).exclude(Exists(better))


def get_leaderboard(limit=25):
    """Leaderboard points = sum of each user's best score per quiz.

    Replaying an easy quiz can never add points; only beating your own best does.
    One SQL query: best attempts, grouped by user, ranked by the database.
    """
    User = get_user_model()
    rows = list(
        best_attempts()
        .values('user')
        .annotate(points=Sum('score'), quizzes=Count('quiz'))
        .annotate(rank=Window(expression=Rank(), order_by=F('points').desc()))
        .order_by('rank', 'user__username')[:limit]
    )
    users = User.objects.in_bulk([row['user'] for row in rows])
    for row in rows:
        row['user'] = users[row['user']]
    return rows
