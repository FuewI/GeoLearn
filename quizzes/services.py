"""Quiz visibility, content validation and moderation, built on core.moderation."""
from django.db.models import Count, Q, Sum

from core import moderation
from core.models import PublicationStatus
from learning.models import Guide

from .models import Quiz

PUBLISH_PERMISSION = 'quizzes.publish_quiz'
OWNER_FIELD = 'creator'


def published_quizzes():
    return Quiz.objects.filter(status=PublicationStatus.PUBLISHED)


def visible_quizzes_for(user):
    return moderation.visible_to(user, Quiz.objects.all(), owner_field=OWNER_FIELD, permission=PUBLISH_PERMISSION)


def can_moderate_quizzes(user):
    return moderation.can_moderate(user, PUBLISH_PERMISSION)


def with_card_data(queryset):
    return (
        queryset
        .select_related('creator')
        .prefetch_related('categories', 'countries')
        .annotate(question_count=Count('questions', distinct=True))
    )


def get_quiz_totals(quiz):
    return quiz.questions.aggregate(question_count=Count('id'), max_points=Sum('points'))


def get_choice_problems(question_type_label, minimum, maximum, choices):
    """Rules for a question's answer choices, given as (text, is_correct) pairs.

    Shared by the choice formset (data being submitted) and by the submission
    check (data already stored), so both apply exactly the same rules.
    """
    problems = []
    texts = [text.strip() for text, _ in choices]
    count = len(choices)
    if minimum == maximum and count != minimum:
        problems.append(f'{question_type_label} questions need exactly {minimum} answer choices.')
    elif not minimum <= count <= maximum:
        problems.append(f'{question_type_label} questions need between {minimum} and {maximum} answer choices.')
    if any(not text for text in texts):
        problems.append('Answer choices cannot be empty.')
    lowered = [text.casefold() for text in texts if text]
    if len(set(lowered)) != len(lowered):
        problems.append('Answer choices must be different from each other.')
    correct = sum(1 for _, is_correct in choices if is_correct)
    if correct != 1:
        problems.append('Mark exactly one answer choice as correct.')
    return problems


def get_question_problems(question):
    minimum, maximum = question.allowed_choice_range
    choices = [(choice.text, choice.is_correct) for choice in question.choices.all()]
    problems = get_choice_problems(question.get_question_type_display(), minimum, maximum, choices)
    if not question.explanation.strip():
        problems.append('Write an explanation that teaches why the answer is correct.')
    return problems


def get_content_problems(quiz):
    problems = []
    questions = list(quiz.questions.prefetch_related('choices'))
    if not questions:
        problems.append('Add at least one question before submitting.')
    if not quiz.categories.exists():
        problems.append('Choose at least one category before submitting.')
    for question in questions:
        for problem in get_question_problems(question):
            problems.append(f'Question {question.order}: {problem}')
    return problems


def get_submission_problems(quiz):
    return moderation.get_submission_problems(quiz, get_content_problems)


def submit_quiz_for_review(quiz, user):
    return moderation.submit_for_review(quiz, user, owner_field=OWNER_FIELD, content_problems=get_content_problems)


reset_to_draft_after_edit = moderation.reset_to_draft_after_edit


def review_quiz(quiz, reviewer, *, approve, note=None):
    return moderation.review(
        quiz,
        reviewer,
        approve=approve,
        note=note,
        owner_field=OWNER_FIELD,
        permission=PUBLISH_PERMISSION,
        content_problems=get_content_problems,
    )


def guides_available_to(user):
    """Guides a creator may link a quiz to: published guides and their own."""
    return Guide.objects.filter(Q(status=PublicationStatus.PUBLISHED) | Q(author=user)).order_by('title')
