from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import PublicationStatus
from learning.models import Category
from quizzes.models import Choice, Question, Quiz

from .models import AttemptStatus, QuizAttempt, UserAnswer
from .services import (
    GameplayError,
    complete_attempt,
    get_category_performance,
    get_leaderboard,
    get_user_stats,
    score_answer,
    start_attempt,
    submit_answer,
)
from .templatetags.progress_tags import duration, percent

User = get_user_model()


def make_quiz(creator, title, *, points=(1, 2, 3), status=PublicationStatus.PUBLISHED, category='flags'):
    """A quiz whose question N has choices 'Right N' (correct) and 'Wrong N'."""
    quiz = Quiz.objects.create(
        creator=creator,
        title=title,
        description='A quiz used in the gameplay tests.',
        status=status,
        published_at=timezone.now() if status == PublicationStatus.PUBLISHED else None,
    )
    quiz.categories.add(Category.objects.get(slug=category))
    for order, value in enumerate(points, start=1):
        question = Question.objects.create(
            quiz=quiz, order=order, text=f'Question {order}?', points=value,
            explanation=f'Explanation {order}: this teaches why Right {order} is right.',
        )
        Choice.objects.create(question=question, order=1, text=f'Wrong {order}', is_correct=False)
        Choice.objects.create(question=question, order=2, text=f'Right {order}', is_correct=True)
    return quiz


def choice(quiz, order, correct):
    return Choice.objects.get(question__quiz=quiz, question__order=order, is_correct=correct)


def play(user, quiz, pattern):
    """Complete a quiz through the service. `pattern` is a string like 'RWR' (Right/Wrong)."""
    attempt, _ = start_attempt(user, quiz)
    for order, mark in enumerate(pattern, start=1):
        selected = choice(quiz, order, mark == 'R')
        submit_answer(attempt, user, question_id=selected.question_id, choice_id=selected.pk)
    attempt.refresh_from_db()
    return attempt


class GameplayTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.creator = User.objects.create_user('creator', 'creator@example.com', 'x')
        cls.player = User.objects.create_user('player', 'player@example.com', 'x')
        cls.rival = User.objects.create_user('rival', 'rival@example.com', 'x')
        cls.quiz = make_quiz(cls.creator, 'Flags Quiz')

    def start(self, quiz=None):
        return self.client.post(reverse('progress:start', kwargs={'slug': (quiz or self.quiz).slug}))

    def answer(self, attempt, selected, question_id=None, **extra):
        return self.client.post(
            reverse('progress:play', kwargs={'pk': attempt.pk}),
            {'question': question_id or selected.question_id, 'choice': selected.pk, **extra},
        )


class StartQuizTests(GameplayTestData):
    def test_starting_creates_attempt_and_redirects_to_play(self):
        self.client.force_login(self.player)
        response = self.start()

        attempt = QuizAttempt.objects.get(user=self.player)
        self.assertRedirects(response, reverse('progress:play', kwargs={'pk': attempt.pk}))
        self.assertEqual(attempt.status, AttemptStatus.IN_PROGRESS)
        self.assertEqual((attempt.score, attempt.max_score), (0, 6))
        self.assertIsNotNone(attempt.started_at)

    def test_anonymous_users_are_sent_to_login(self):
        url = reverse('progress:start', kwargs={'slug': self.quiz.slug})
        self.assertRedirects(self.client.post(url), f"{reverse('accounts:login')}?next={url}")
        self.assertFalse(QuizAttempt.objects.exists())

    def test_start_requires_post(self):
        self.client.force_login(self.player)
        self.assertEqual(self.client.get(reverse('progress:start', kwargs={'slug': self.quiz.slug})).status_code, 405)

    def test_unpublished_quizzes_cannot_be_started(self):
        self.client.force_login(self.player)
        for status in (PublicationStatus.DRAFT, PublicationStatus.PENDING, PublicationStatus.REJECTED):
            quiz = make_quiz(self.creator, f'{status} quiz', status=status)
            self.assertEqual(self.start(quiz).status_code, 404)
        self.assertFalse(QuizAttempt.objects.exists())

    def test_published_quiz_with_invalid_content_cannot_be_started(self):
        Choice.objects.filter(question__quiz=self.quiz, question__order=1).update(is_correct=False)
        with self.assertRaises(GameplayError):
            start_attempt(self.player, self.quiz)

    def test_repeated_start_resumes_instead_of_duplicating(self):
        self.client.force_login(self.player)
        first, second = self.start(), self.start()

        self.assertEqual(first.url, second.url)
        self.assertEqual(QuizAttempt.objects.filter(user=self.player).count(), 1)

    def test_completed_quiz_can_be_replayed_with_a_new_attempt(self):
        finished = play(self.player, self.quiz, 'RRR')
        replay, created = start_attempt(self.player, self.quiz)

        self.assertTrue(created)
        self.assertNotEqual(replay.pk, finished.pk)


class AnswerSubmissionTests(GameplayTestData):
    def setUp(self):
        self.client.force_login(self.player)
        self.attempt, _ = start_attempt(self.player, self.quiz)

    def test_play_page_shows_choices_without_revealing_the_answer(self):
        response = self.client.get(reverse('progress:play', kwargs={'pk': self.attempt.pk}))

        self.assertContains(response, 'Question 1?')
        self.assertContains(response, 'Right 1')
        self.assertNotContains(response, 'Explanation 1')
        self.assertNotContains(response, 'is_correct')

    def test_correct_answer_awards_points_and_shows_feedback(self):
        response = self.answer(self.attempt, choice(self.quiz, 1, True))

        answer = UserAnswer.objects.get(attempt=self.attempt)
        self.assertRedirects(response, reverse('progress:feedback', kwargs={'pk': self.attempt.pk, 'answer_pk': answer.pk}))
        self.assertTrue(answer.is_correct)
        self.assertEqual((answer.points_awarded, answer.max_points), (1, 1))
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.score, 1)

        feedback = self.client.get(response.url)
        self.assertContains(feedback, 'Correct!')
        self.assertContains(feedback, 'Explanation 1')

    def test_incorrect_answer_awards_nothing_and_explains_the_correct_answer(self):
        response = self.answer(self.attempt, choice(self.quiz, 1, False))
        feedback = self.client.get(response.url)

        answer = UserAnswer.objects.get(attempt=self.attempt)
        self.assertFalse(answer.is_correct)
        self.assertEqual(answer.points_awarded, 0)
        self.assertEqual((answer.selected_choice_text, answer.correct_choice_text), ('Wrong 1', 'Right 1'))
        self.assertContains(feedback, 'Not quite')
        self.assertContains(feedback, 'Right 1')
        self.assertContains(feedback, 'Explanation 1')

    def test_same_question_cannot_be_answered_twice(self):
        self.answer(self.attempt, choice(self.quiz, 1, False))
        self.answer(self.attempt, choice(self.quiz, 1, True))  # retry with the right answer

        self.assertEqual(self.attempt.answers.count(), 1)
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.score, 0)
        with self.assertRaises(GameplayError):
            selected = choice(self.quiz, 1, True)
            submit_answer(self.attempt, self.player, question_id=selected.question_id, choice_id=selected.pk)

    def test_choice_from_another_question_is_rejected(self):
        other_question_choice = choice(self.quiz, 2, True)
        response = self.answer(self.attempt, other_question_choice, question_id=choice(self.quiz, 1, True).question_id)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.attempt.answers.exists())
        with self.assertRaises(GameplayError):
            submit_answer(
                self.attempt, self.player,
                question_id=choice(self.quiz, 1, True).question_id, choice_id=other_question_choice.pk,
            )

    def test_questions_cannot_be_skipped(self):
        later = choice(self.quiz, 3, True)
        self.answer(self.attempt, later)  # question 3 while question 1 is current

        self.assertFalse(self.attempt.answers.exists())

    def test_submitted_score_and_correctness_are_ignored(self):
        self.answer(self.attempt, choice(self.quiz, 1, False), score=999, is_correct='true', points_awarded=50)

        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.score, 0)
        self.assertFalse(self.attempt.answers.get().is_correct)

    def test_refreshing_feedback_does_not_award_points_again(self):
        response = self.answer(self.attempt, choice(self.quiz, 1, True))
        for _ in range(3):
            self.client.get(response.url)

        self.attempt.refresh_from_db()
        self.assertEqual((self.attempt.score, self.attempt.answers.count()), (1, 1))

    def test_other_users_cannot_see_or_play_the_attempt(self):
        self.client.force_login(self.rival)
        play_url = reverse('progress:play', kwargs={'pk': self.attempt.pk})

        self.assertEqual(self.client.get(play_url).status_code, 404)
        self.assertEqual(self.answer(self.attempt, choice(self.quiz, 1, True)).status_code, 404)
        self.assertFalse(self.attempt.answers.exists())
        with self.assertRaises(GameplayError):
            selected = choice(self.quiz, 1, True)
            submit_answer(self.attempt, self.rival, question_id=selected.question_id, choice_id=selected.pk)


class CompletionTests(GameplayTestData):
    def test_score_and_completion_after_the_last_question(self):
        self.client.force_login(self.player)
        attempt, _ = start_attempt(self.player, self.quiz)
        for order, correct in ((1, True), (2, False), (3, True)):
            response = self.answer(attempt, choice(self.quiz, order, correct))

        attempt.refresh_from_db()
        self.assertEqual(attempt.status, AttemptStatus.COMPLETED)
        self.assertIsNotNone(attempt.completed_at)
        self.assertEqual((attempt.score, attempt.max_score), (4, 6))
        self.assertContains(self.client.get(response.url), reverse('progress:results', kwargs={'pk': attempt.pk}))

    def test_no_answers_after_completion_and_completion_is_idempotent(self):
        attempt = play(self.player, self.quiz, 'RWR')
        completed_at = attempt.completed_at

        self.client.force_login(self.player)
        response = self.answer(attempt, choice(self.quiz, 2, True))
        self.assertRedirects(response, reverse('progress:results', kwargs={'pk': attempt.pk}))

        again = complete_attempt(attempt)
        self.assertEqual((again.score, again.completed_at), (4, completed_at))
        self.assertEqual(attempt.answers.count(), 3)

    def test_history_survives_content_changes(self):
        attempt = play(self.player, self.quiz, 'WRR')
        Question.objects.filter(quiz=self.quiz, order=1).delete()
        Question.objects.filter(quiz=self.quiz, order=2).update(text='Rewritten', points=50)

        self.client.force_login(self.player)
        response = self.client.get(reverse('progress:results', kwargs={'pk': attempt.pk}))

        self.assertContains(response, 'Question 1?')
        self.assertContains(response, 'Explanation 1')
        self.assertNotContains(response, 'Rewritten')
        attempt.refresh_from_db()
        self.assertEqual((attempt.score, attempt.max_score), (5, 6))

    def test_unfinished_attempt_redirects_from_results_to_play(self):
        attempt, _ = start_attempt(self.player, self.quiz)
        self.client.force_login(self.player)
        response = self.client.get(reverse('progress:results', kwargs={'pk': attempt.pk}))
        self.assertRedirects(response, reverse('progress:play', kwargs={'pk': attempt.pk}))


class ResultsAccessTests(GameplayTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.attempt = play(cls.player, cls.quiz, 'RWR')
        cls.url = reverse('progress:results', kwargs={'pk': cls.attempt.pk})

    def test_owner_sees_results_with_review(self):
        self.client.force_login(self.player)
        response = self.client.get(self.url)

        self.assertEqual(response.context['correct_count'], 2)
        self.assertEqual(response.context['incorrect_count'], 1)
        self.assertAlmostEqual(response.context['accuracy'], 2 / 3)
        self.assertContains(response, 'Explanation 2')
        self.assertContains(response, 'Play again')

    def test_other_users_and_visitors_cannot_see_results(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.rival)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_administrators_with_permission_can_see_results(self):
        self.rival.user_permissions.add(Permission.objects.get(codename='view_quizattempt'))
        self.client.force_login(self.rival)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Play again')

    def test_feedback_page_is_private(self):
        answer = self.attempt.answers.first()
        url = reverse('progress:feedback', kwargs={'pk': self.attempt.pk, 'answer_pk': answer.pk})
        self.client.force_login(self.rival)
        self.assertEqual(self.client.get(url).status_code, 404)


class StatisticsTests(GameplayTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.architecture_quiz = make_quiz(cls.creator, 'Houses Quiz', points=(2, 2), category='architecture')
        play(cls.player, cls.quiz, 'RWR')                  # 4 points, 2/3 correct (flags)
        play(cls.player, cls.quiz, 'RRR')                  # 6 points, 3/3 correct (flags)
        play(cls.player, cls.architecture_quiz, 'WW')      # 0 points, 0/2 correct (architecture)
        unfinished, _ = start_attempt(cls.player, cls.architecture_quiz)
        first = choice(cls.architecture_quiz, 1, True)
        submit_answer(unfinished, cls.player, question_id=first.question_id, choice_id=first.pk)

    def test_personal_statistics_use_completed_attempts_only(self):
        stats = get_user_stats(self.player)

        self.assertEqual(stats['completed_attempts'], 3)
        self.assertEqual(stats['distinct_quizzes'], 2)
        self.assertEqual((stats['answered'], stats['correct'], stats['incorrect']), (8, 5, 3))
        self.assertEqual(stats['points'], 10)
        self.assertAlmostEqual(stats['accuracy'], 5 / 8)

    def test_category_strengths_and_weaknesses(self):
        performance = get_category_performance(self.player)

        self.assertEqual([row['category'].slug for row in performance['best']], ['flags', 'architecture'])
        self.assertEqual([row['category'].slug for row in performance['needs_improvement']], ['architecture'])
        self.assertEqual(performance['best'][0]['answered'], 6)

    def test_new_user_has_empty_statistics(self):
        stats = get_user_stats(self.rival)
        self.assertEqual((stats['completed_attempts'], stats['points']), (0, 0))
        self.assertIsNone(stats['accuracy'])

        self.client.force_login(self.rival)
        self.assertContains(self.client.get(reverse('progress:dashboard')), 'You have not completed any quizzes yet')

    def test_history_lists_only_own_completed_attempts_with_filter_and_sort(self):
        play(self.rival, self.quiz, 'RRR')
        self.client.force_login(self.player)
        url = reverse('progress:history')

        attempts = self.client.get(url, {'sort': 'score'}).context['attempts']
        self.assertEqual([attempt.score for attempt in attempts], [6, 4, 0])
        self.assertTrue(all(attempt.user_id == self.player.pk for attempt in attempts))

        flags_only = self.client.get(url, {'category': 'architecture'}).context['attempts']
        self.assertEqual([attempt.quiz for attempt in flags_only], [self.architecture_quiz])

    def test_leaderboard_counts_only_best_score_per_quiz(self):
        play(self.rival, self.quiz, 'RRR')
        play(self.rival, self.quiz, 'RRR')  # replaying does not add points
        rows = {row['user'].username: row for row in get_leaderboard()}

        self.assertEqual((rows['player']['points'], rows['player']['quizzes']), (6, 2))
        self.assertEqual((rows['rival']['points'], rows['rival']['quizzes']), (6, 1))
        self.assertEqual(rows['player']['rank'], rows['rival']['rank'])  # tie shares a rank
        self.assertNotIn('creator', rows)

    def test_leaderboard_page_is_public(self):
        response = self.client.get(reverse('progress:leaderboard'))
        self.assertContains(response, 'player')


class ScoringAndFilterTests(SimpleTestCase):
    def test_score_answer(self):
        question = Question(points=3)
        self.assertEqual(score_answer(question, Choice(is_correct=True)), 3)
        self.assertEqual(score_answer(question, Choice(is_correct=False)), 0)

    def test_percent_and_duration_filters(self):
        self.assertEqual(percent(2 / 3), '67%')
        self.assertEqual(percent(None), '–')
        self.assertEqual(duration(timedelta(seconds=42)), '42 s')
        self.assertEqual(duration(timedelta(minutes=3, seconds=5)), '3 min 05 s')
        self.assertEqual(duration(timedelta(hours=1, minutes=4)), '1 h 4 min')
