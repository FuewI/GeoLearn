from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import ExpressionWrapper, F, FloatField
from django.db.models.functions import NullIf
from django.shortcuts import redirect
from django.views import View
from django.views.generic import DetailView, FormView, ListView, TemplateView
from django.views.generic.detail import SingleObjectMixin

from quizzes.services import published_quizzes

from .forms import AnswerForm, HistoryFilterForm
from .models import AttemptStatus, QuizAttempt, UserAnswer
from .services import (
    GameplayError,
    accuracy,
    completed_attempts_for,
    complete_attempt,
    current_question,
    get_category_performance,
    get_leaderboard,
    get_progress,
    get_user_stats,
    start_attempt,
    submit_answer,
    with_answer_counts,
)

VIEW_ALL_RESULTS_PERMISSION = 'progress.view_quizattempt'


class OwnAttemptMixin(LoginRequiredMixin):
    """Attempts are looked up among the current user's attempts only (404 otherwise)."""

    def get_attempt_queryset(self):
        return QuizAttempt.objects.filter(user=self.request.user).select_related('quiz')


class StartQuizView(LoginRequiredMixin, SingleObjectMixin, View):
    """POST only. Starts a new attempt, or resumes the unfinished one."""

    http_method_names = ['post']

    def get_queryset(self):
        return published_quizzes()  # unpublished quizzes: 404

    def post(self, request, *args, **kwargs):
        quiz = self.get_object()
        try:
            attempt, created = start_attempt(request.user, quiz)
        except GameplayError as exc:
            messages.error(request, str(exc))
            return redirect(quiz.get_absolute_url())
        if not created:
            messages.info(request, 'Welcome back: you are continuing your unfinished attempt.')
        return redirect('progress:play', pk=attempt.pk)


class PlayView(OwnAttemptMixin, SingleObjectMixin, FormView):
    """Shows the current question and accepts its answer.

    The URL names the attempt, never a question: the server decides which
    question comes next, so questions cannot be skipped by editing the URL.
    """

    template_name = 'progress/play.html'
    form_class = AnswerForm
    context_object_name = 'attempt'

    def get_queryset(self):
        return self.get_attempt_queryset()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.object = self.get_object()
        if self.object.is_completed:
            if request.method == 'POST':
                messages.error(request, 'This attempt is already finished, so no more answers can be submitted.')
            return redirect('progress:results', pk=self.object.pk)
        self.question = current_question(self.object)
        if self.question is None:
            complete_attempt(self.object)
            return redirect('progress:results', pk=self.object.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['question'] = self.question
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            quiz=self.object.quiz,
            question=self.question,
            progress=get_progress(self.object),
            paused=not self.object.quiz.is_published,
        )
        return context

    def form_valid(self, form):
        try:
            answer = submit_answer(
                self.object,
                self.request.user,
                question_id=form.cleaned_data['question'],
                choice_id=form.cleaned_data['choice'].pk,
            )
        except GameplayError as exc:
            messages.error(self.request, str(exc))
            return redirect('progress:play', pk=self.object.pk)
        # Post/Redirect/Get: refreshing the feedback page cannot resubmit the answer.
        return redirect('progress:feedback', pk=self.object.pk, answer_pk=answer.pk)


class AnswerFeedbackView(LoginRequiredMixin, DetailView):
    template_name = 'progress/feedback.html'
    context_object_name = 'answer'
    pk_url_kwarg = 'answer_pk'

    def get_queryset(self):
        return UserAnswer.objects.filter(
            attempt__pk=self.kwargs['pk'],
            attempt__user=self.request.user,
        ).select_related('attempt__quiz', 'question')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        attempt = self.object.attempt
        context.update(
            attempt=attempt,
            quiz=attempt.quiz,
            question=self.object.question,  # None if deleted since; the snapshot still works
            progress=get_progress(attempt),
        )
        return context


class ResultsView(LoginRequiredMixin, DetailView):
    """Detailed results: the attempt's owner, plus administrators allowed to view attempts."""

    template_name = 'progress/results.html'
    context_object_name = 'attempt'

    def get_queryset(self):
        queryset = QuizAttempt.objects.select_related('quiz__guide', 'user')
        if self.request.user.has_perm(VIEW_ALL_RESULTS_PERMISSION):
            return queryset
        return queryset.filter(user=self.request.user)

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.is_completed and self.object.user_id == request.user.pk:
            return redirect('progress:play', pk=self.object.pk)
        return self.render_to_response(self.get_context_data(object=self.object))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        attempt = self.object
        answers = list(
            attempt.answers.select_related('question').order_by('question_order', 'answered_at')
        )
        correct = sum(answer.is_correct for answer in answers)
        guide = attempt.quiz.guide
        context.update(
            quiz=attempt.quiz,
            answers=answers,
            correct_count=correct,
            incorrect_count=len(answers) - correct,
            accuracy=accuracy(correct, len(answers)),
            is_owner=attempt.user_id == self.request.user.pk,
            related_guide=guide if guide is not None and guide.is_published else None,
            can_replay=attempt.quiz.is_published,
        )
        return context


class LearningDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'progress/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update(
            stats=get_user_stats(user),
            categories=get_category_performance(user),
            recent_attempts=with_answer_counts(completed_attempts_for(user))
            .select_related('quiz')
            .order_by('-completed_at')[:5],
            open_attempts=QuizAttempt.objects.filter(user=user, status=AttemptStatus.IN_PROGRESS)
            .select_related('quiz')
            .order_by('-started_at'),
        )
        return context


class QuizHistoryView(LoginRequiredMixin, ListView):
    """The current user's completed attempts. There is no user id in the URL to tamper with."""

    template_name = 'progress/history.html'
    context_object_name = 'attempts'
    paginate_by = 10

    def get_queryset(self):
        self.filter_form = HistoryFilterForm(self.request.GET)
        attempts = (
            with_answer_counts(completed_attempts_for(self.request.user))
            .select_related('quiz')
            .annotate(score_ratio=ExpressionWrapper(
                F('score') * 1.0 / NullIf(F('max_score'), 0), output_field=FloatField(),
            ))
        )
        return self.filter_form.filter(attempts)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        context['open_attempts'] = (
            QuizAttempt.objects
            .filter(user=self.request.user, status=AttemptStatus.IN_PROGRESS)
            .select_related('quiz')
        )
        return context


class LeaderboardView(TemplateView):
    template_name = 'progress/leaderboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['rows'] = get_leaderboard()
        return context
