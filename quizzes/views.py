from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, FormView, ListView, UpdateView
from django.views.generic.detail import SingleObjectMixin

from core.models import PublicationStatus
from progress.services import find_open_attempt, get_play_problems

from .forms import ChoiceFormSet, QuestionForm, QuizEditForm, QuizFilterForm, QuizForm, QuizReviewForm
from .mixins import OwnQuizQuestionMixin, OwnQuizzesMixin
from .models import Question, Quiz
from .services import (
    can_moderate_quizzes,
    get_quiz_totals,
    get_submission_problems,
    published_quizzes,
    reset_to_draft_after_edit,
    review_quiz,
    submit_quiz_for_review,
    visible_quizzes_for,
    with_card_data,
)

RETURNED_TO_DRAFT = (
    'Because the quiz was {previous}, it has been moved back to Draft. '
    'Submit it for review again when you are ready.'
)


def _warn_if_returned_to_draft(request, previous_status):
    if previous_status:
        label = PublicationStatus(previous_status).label.lower()
        messages.warning(request, RETURNED_TO_DRAFT.format(previous=label))


def _can_review(user, quiz):
    return (
        can_moderate_quizzes(user)
        and quiz.creator_id != user.pk
        and quiz.status in (PublicationStatus.PENDING, PublicationStatus.PUBLISHED)
    )


# Public pages ---------------------------------------------------------------

class QuizListView(ListView):
    template_name = 'quizzes/quiz_list.html'
    context_object_name = 'quizzes'
    paginate_by = 9

    def get_queryset(self):
        self.filter_form = QuizFilterForm(self.request.GET)
        return self.filter_form.filter(with_card_data(published_quizzes()))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context


class QuizDetailView(DetailView):
    """Public overview. Questions, choices and explanations are deliberately not shown here."""

    template_name = 'quizzes/quiz_detail.html'
    context_object_name = 'quiz'

    def get_queryset(self):
        # Unpublished quizzes are only visible to their creator and to moderators (404 otherwise).
        return with_card_data(visible_quizzes_for(self.request.user)).select_related('guide')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        quiz, user = self.object, self.request.user
        is_owner = user.is_authenticated and quiz.creator_id == user.pk
        context.update(
            totals=get_quiz_totals(quiz),
            is_owner=is_owner,
            can_preview=is_owner or can_moderate_quizzes(user),
            show_guide=quiz.guide is not None and quiz.guide.is_published,
            play_problems=get_play_problems(quiz),
            open_attempt=find_open_attempt(user, quiz) if user.is_authenticated else None,
        )
        return context


# Creator area ---------------------------------------------------------------

class QuizCreateView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    permission_required = 'quizzes.add_quiz'
    form_class = QuizForm
    template_name = 'quizzes/quiz_form.html'
    success_message = 'Quiz "%(title)s" created as a draft. Now add its questions.'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        # Creator and status come from the server, never from submitted data.
        form.instance.creator = self.request.user
        form.instance.status = PublicationStatus.DRAFT
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('quizzes:question-list', kwargs={'slug': self.object.slug})


class QuizUpdateView(OwnQuizzesMixin, SuccessMessageMixin, UpdateView):
    permission_required = 'quizzes.change_quiz'
    form_class = QuizEditForm
    template_name = 'quizzes/quiz_form.html'
    success_message = 'Quiz "%(title)s" updated.'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        previous = reset_to_draft_after_edit(form.instance, commit=False)
        response = super().form_valid(form)
        _warn_if_returned_to_draft(self.request, previous)
        return response

    def get_success_url(self):
        return reverse('quizzes:question-list', kwargs={'slug': self.object.slug})


class QuizDeleteView(OwnQuizzesMixin, DeleteView):
    permission_required = 'quizzes.delete_quiz'
    template_name = 'quizzes/quiz_confirm_delete.html'
    context_object_name = 'quiz'
    success_url = reverse_lazy('learning:creator-dashboard')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['has_attempts'] = self.object.attempts.exists()
        return context

    def form_valid(self, form):
        title = self.object.title
        try:
            response = super().form_valid(form)
        except ProtectedError:
            # QuizAttempt.quiz is PROTECT: played quizzes keep their history.
            messages.error(
                self.request,
                f'"{title}" has been played, so it cannot be deleted. Players\' results must be kept.',
            )
            return redirect('learning:creator-dashboard')
        messages.success(self.request, f'Quiz "{title}" deleted.')
        return response


class QuizSubmitView(OwnQuizzesMixin, SingleObjectMixin, View):
    permission_required = 'quizzes.change_quiz'
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        quiz = self.get_object()
        try:
            submit_quiz_for_review(quiz, request.user)
        except ValidationError as exc:
            for problem in exc.messages:
                messages.error(request, problem)
            return redirect('quizzes:question-list', slug=quiz.slug)
        except PermissionDenied as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f'"{quiz.title}" was submitted for review.')
        return redirect('learning:creator-dashboard')


class QuizPreviewView(LoginRequiredMixin, DetailView):
    """Full quiz with answers and explanations, for its creator and for moderators only."""

    template_name = 'quizzes/quiz_preview.html'
    context_object_name = 'quiz'

    def get_queryset(self):
        queryset = with_card_data(Quiz.objects.all()).select_related('guide')
        if can_moderate_quizzes(self.request.user):
            return queryset
        return queryset.filter(creator=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        quiz, user = self.object, self.request.user
        can_review = _can_review(user, quiz)
        context.update(
            questions=quiz.questions.prefetch_related('choices'),
            totals=get_quiz_totals(quiz),
            is_owner=quiz.creator_id == user.pk,
            submission_problems=get_submission_problems(quiz),
            can_review=can_review,
            review_form=QuizReviewForm() if can_review else None,
        )
        return context


# Questions and answer choices -----------------------------------------------

class QuestionListView(OwnQuizQuestionMixin, ListView):
    permission_required = 'quizzes.change_quiz'
    template_name = 'quizzes/question_list.html'
    context_object_name = 'questions'

    def get_queryset(self):
        return super().get_queryset().prefetch_related('choices')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['submission_problems'] = get_submission_problems(self.quiz)
        context['totals'] = get_quiz_totals(self.quiz)
        return context


class QuestionFormMixin(OwnQuizQuestionMixin):
    """Saves a question and its answer choices together, or not at all."""

    form_class = QuestionForm
    template_name = 'quizzes/question_form.html'
    success_text = 'Question saved.'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['quiz'] = self.quiz
        if kwargs.get('instance') is None:
            kwargs['instance'] = Question(quiz=self.quiz)
        return kwargs

    def get_formset(self, form):
        # The formset shares the form's Question instance, so after form.is_valid()
        # the choice rules see the question type that was just submitted.
        data = self.request.POST if self.request.method == 'POST' else None
        return ChoiceFormSet(data, instance=form.instance, prefix='choices')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'formset' not in context:
            context['formset'] = self.get_formset(context['form'])
        return context

    def post(self, request, *args, **kwargs):
        form = self.get_form()
        form_valid = form.is_valid()  # must run first: it copies question_type onto the instance
        formset = self.get_formset(form)
        formset_valid = formset.is_valid()
        if form_valid and formset_valid:
            return self.form_valid(form, formset)
        return self.render_to_response(self.get_context_data(form=form, formset=formset))

    def form_valid(self, form, formset):
        with transaction.atomic():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            previous = reset_to_draft_after_edit(self.quiz)
        messages.success(self.request, self.success_text)
        _warn_if_returned_to_draft(self.request, previous)
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse('quizzes:question-list', kwargs={'slug': self.quiz.slug})


class QuestionCreateView(QuestionFormMixin, CreateView):
    permission_required = 'quizzes.add_question'
    success_text = 'Question added.'

    def post(self, request, *args, **kwargs):
        self.object = None
        return super().post(request, *args, **kwargs)


class QuestionUpdateView(QuestionFormMixin, UpdateView):
    permission_required = 'quizzes.change_question'
    context_object_name = 'question'
    success_text = 'Question updated.'

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)


class QuestionDeleteView(OwnQuizQuestionMixin, DeleteView):
    permission_required = 'quizzes.delete_question'
    template_name = 'quizzes/question_confirm_delete.html'
    context_object_name = 'question'

    def get_success_url(self):
        return reverse('quizzes:question-list', kwargs={'slug': self.quiz.slug})

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            previous = reset_to_draft_after_edit(self.quiz)
        messages.success(self.request, 'Question deleted.')
        _warn_if_returned_to_draft(self.request, previous)
        return response


# Moderation -----------------------------------------------------------------

class QuizReviewView(PermissionRequiredMixin, SingleObjectMixin, FormView):
    permission_required = 'quizzes.publish_quiz'
    form_class = QuizReviewForm
    http_method_names = ['post']
    model = Quiz

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def _back_to_preview(self):
        return redirect('quizzes:quiz-preview', slug=self.object.slug)

    def form_invalid(self, form):
        messages.error(self.request, 'Choose whether to approve or reject the quiz.')
        return self._back_to_preview()

    def form_valid(self, form):
        try:
            quiz = review_quiz(
                self.object,
                self.request.user,
                approve=form.is_approval,
                note=form.cleaned_data['moderation_note'],
            )
        except ValidationError as exc:
            messages.error(self.request, ' '.join(exc.messages))
            return self._back_to_preview()
        except PermissionDenied as exc:
            messages.error(self.request, str(exc))
            return self._back_to_preview()

        messages.success(self.request, f'"{quiz.title}" is now {quiz.get_status_display().lower()}.')
        return redirect('learning:review-list')
