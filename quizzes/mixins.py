from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property

from .models import Quiz


class OwnQuizzesMixin(PermissionRequiredMixin):
    """Creator views over the current user's own quizzes.

    Other creators' quizzes are excluded from the queryset, so changing the slug
    in the URL returns 404 instead of exposing or modifying their content.
    """

    def get_queryset(self):
        return Quiz.objects.filter(creator=self.request.user)


class OwnQuizQuestionMixin(PermissionRequiredMixin):
    """Question views nested under /creator/quizzes/<slug>/questions/.

    The parent quiz must belong to the current user, and questions are looked
    up only inside that quiz, so a question id from another quiz returns 404.
    """

    @cached_property
    def quiz(self):
        return get_object_or_404(Quiz, slug=self.kwargs['slug'], creator=self.request.user)

    def get_queryset(self):
        return self.quiz.questions.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['quiz'] = self.quiz
        return context
