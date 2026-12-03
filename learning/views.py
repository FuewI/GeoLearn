from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, FormView, ListView, UpdateView
from django.views.generic.detail import SingleObjectMixin

from core.models import PublicationStatus
from quizzes.models import Quiz
from quizzes.services import can_moderate_quizzes, published_quizzes, with_card_data as quiz_card_data

from .forms import GuideEditForm, GuideFilterForm, GuideForm, GuideReviewForm, GuideSectionForm
from .mixins import OwnGuideSectionMixin, OwnGuidesMixin
from .models import Category, Guide
from .services import (
    can_moderate_guides,
    get_submission_problems,
    published_guides,
    reset_to_draft_after_edit,
    review_guide,
    submit_guide_for_review,
    visible_guides_for,
)

RETURNED_TO_DRAFT = (
    'Because the guide was {previous}, it has been moved back to Draft. '
    'Submit it for review again when you are ready.'
)


def _with_card_data(queryset):
    return queryset.select_related('author').prefetch_related('categories', 'countries')


def _warn_if_returned_to_draft(request, previous_status):
    if previous_status:
        label = PublicationStatus(previous_status).label.lower()
        messages.warning(request, RETURNED_TO_DRAFT.format(previous=label))


# Public pages ---------------------------------------------------------------

class CategoryListView(ListView):
    template_name = 'learning/category_list.html'
    context_object_name = 'categories'

    def get_queryset(self):
        return Category.objects.annotate(
            guide_count=Count(
                'guides',
                filter=Q(guides__status=PublicationStatus.PUBLISHED),
                distinct=True,
            ),
        )


class CategoryDetailView(DetailView):
    model = Category
    template_name = 'learning/category_detail.html'
    context_object_name = 'category'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['guides'] = _with_card_data(published_guides().filter(categories=self.object))
        context['quizzes'] = quiz_card_data(published_quizzes().filter(categories=self.object))
        return context


class GuideListView(ListView):
    template_name = 'learning/guide_list.html'
    context_object_name = 'guides'
    paginate_by = 9

    def get_queryset(self):
        self.filter_form = GuideFilterForm(self.request.GET)
        return self.filter_form.filter(_with_card_data(published_guides()))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context


class GuideDetailView(DetailView):
    template_name = 'learning/guide_detail.html'
    context_object_name = 'guide'

    def get_queryset(self):
        # Unpublished guides are only visible to their author and to moderators (404 otherwise).
        return _with_card_data(visible_guides_for(self.request.user))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        guide = self.object
        user = self.request.user
        is_owner = user.is_authenticated and guide.author_id == user.pk
        can_review = (
            can_moderate_guides(user)
            and not is_owner
            and guide.status in (PublicationStatus.PENDING, PublicationStatus.PUBLISHED)
        )
        context.update(
            sections=guide.sections.all(),
            quizzes=quiz_card_data(published_quizzes().filter(guide=guide)),
            is_owner=is_owner,
            can_review=can_review,
            review_form=GuideReviewForm() if can_review else None,
        )
        return context


# Creator area ---------------------------------------------------------------

class CreatorDashboardView(PermissionRequiredMixin, ListView):
    """The creator's guides and quizzes, optionally narrowed to one status (?status=pending)."""

    permission_required = 'learning.add_guide'
    template_name = 'learning/creator_dashboard.html'
    context_object_name = 'guides'

    def get_status_filter(self):
        status = self.request.GET.get('status', '')
        return status if status in PublicationStatus.values else ''

    def _filtered(self, queryset):
        status = self.get_status_filter()
        return queryset.filter(status=status) if status else queryset

    def get_queryset(self):
        guides = Guide.objects.filter(author=self.request.user).annotate(section_count=Count('sections'))
        return self._filtered(guides).order_by('-updated_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        quizzes = Quiz.objects.filter(creator=user).annotate(question_count=Count('questions'))
        counts = {status: 0 for status in PublicationStatus.values}
        for model, owner in ((Guide, 'author'), (Quiz, 'creator')):
            rows = model.objects.filter(**{owner: user}).values('status').annotate(total=Count('id'))
            for row in rows:
                counts[row['status']] += row['total']
        context.update(
            quizzes=self._filtered(quizzes).order_by('-updated_at'),
            can_create_quizzes=user.has_perm('quizzes.add_quiz'),
            status_filter=self.get_status_filter(),
            status_tabs=[
                (value, label, counts[value])
                for value, label in PublicationStatus.choices
                if value != PublicationStatus.ARCHIVED
            ],
            total_count=sum(counts.values()),
        )
        return context


class GuideCreateView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    permission_required = 'learning.add_guide'
    form_class = GuideForm
    template_name = 'learning/guide_form.html'
    success_message = 'Guide "%(title)s" created as a draft. Now add its sections.'

    def form_valid(self, form):
        # Author and status come from the server, never from submitted data.
        form.instance.author = self.request.user
        form.instance.status = PublicationStatus.DRAFT
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('learning:section-list', kwargs={'slug': self.object.slug})


class GuideUpdateView(OwnGuidesMixin, SuccessMessageMixin, UpdateView):
    permission_required = 'learning.change_guide'
    form_class = GuideEditForm
    template_name = 'learning/guide_form.html'
    success_message = 'Guide "%(title)s" updated.'
    success_url = reverse_lazy('learning:creator-dashboard')

    def form_valid(self, form):
        previous = reset_to_draft_after_edit(form.instance, commit=False)
        response = super().form_valid(form)
        _warn_if_returned_to_draft(self.request, previous)
        return response


class GuideDeleteView(OwnGuidesMixin, DeleteView):
    permission_required = 'learning.delete_guide'
    template_name = 'learning/guide_confirm_delete.html'
    context_object_name = 'guide'
    success_url = reverse_lazy('learning:creator-dashboard')

    def form_valid(self, form):
        title = self.object.title
        response = super().form_valid(form)
        messages.success(self.request, f'Guide "{title}" deleted.')
        return response


class GuideSubmitView(OwnGuidesMixin, SingleObjectMixin, View):
    permission_required = 'learning.change_guide'
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        guide = self.get_object()
        try:
            submit_guide_for_review(guide, request.user)
        except ValidationError as exc:
            for problem in exc.messages:
                messages.error(request, problem)
        except PermissionDenied as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f'"{guide.title}" was submitted for review.')
        return redirect('learning:creator-dashboard')


# Guide sections -------------------------------------------------------------

class SectionListView(OwnGuideSectionMixin, ListView):
    permission_required = 'learning.change_guide'
    template_name = 'learning/section_list.html'
    context_object_name = 'sections'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['submission_problems'] = get_submission_problems(self.guide)
        return context


class SectionFormMixin(OwnGuideSectionMixin):
    form_class = GuideSectionForm
    template_name = 'learning/section_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['guide'] = self.guide
        return kwargs

    def get_success_url(self):
        return reverse('learning:section-list', kwargs={'slug': self.guide.slug})


class SectionCreateView(SectionFormMixin, CreateView):
    permission_required = 'learning.add_guidesection'

    def form_valid(self, form):
        form.instance.guide = self.guide
        response = super().form_valid(form)
        messages.success(self.request, 'Section added.')
        _warn_if_returned_to_draft(self.request, reset_to_draft_after_edit(self.guide))
        return response


class SectionUpdateView(SectionFormMixin, UpdateView):
    permission_required = 'learning.change_guidesection'
    context_object_name = 'section'

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Section updated.')
        _warn_if_returned_to_draft(self.request, reset_to_draft_after_edit(self.guide))
        return response


class SectionDeleteView(OwnGuideSectionMixin, DeleteView):
    permission_required = 'learning.delete_guidesection'
    template_name = 'learning/section_confirm_delete.html'
    context_object_name = 'section'

    def get_success_url(self):
        return reverse('learning:section-list', kwargs={'slug': self.guide.slug})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Section deleted.')
        _warn_if_returned_to_draft(self.request, reset_to_draft_after_edit(self.guide))
        return response


# Moderation -----------------------------------------------------------------

class GuideReviewListView(PermissionRequiredMixin, ListView):
    """Moderation queue: pending guides and quizzes the user is allowed to review."""

    template_name = 'learning/review_list.html'
    context_object_name = 'pending_guides'

    def has_permission(self):
        user = self.request.user
        return can_moderate_guides(user) or can_moderate_quizzes(user)

    def get_queryset(self):
        if not can_moderate_guides(self.request.user):
            return Guide.objects.none()
        return (
            Guide.objects
            .filter(status=PublicationStatus.PENDING)
            .select_related('author')
            .annotate(section_count=Count('sections'))
            .order_by('updated_at')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['can_review_guides'] = can_moderate_guides(user)
        context['can_review_quizzes'] = can_moderate_quizzes(user)
        context['pending_quizzes'] = (
            Quiz.objects
            .filter(status=PublicationStatus.PENDING)
            .select_related('creator')
            .annotate(question_count=Count('questions'))
            .order_by('updated_at')
            if context['can_review_quizzes'] else Quiz.objects.none()
        )
        return context


class GuideReviewView(PermissionRequiredMixin, SingleObjectMixin, FormView):
    permission_required = 'learning.publish_guide'
    form_class = GuideReviewForm
    http_method_names = ['post']
    model = Guide

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        messages.error(self.request, 'Choose whether to approve or reject the guide.')
        return redirect(self.object.get_absolute_url())

    def form_valid(self, form):
        try:
            guide = review_guide(
                self.object,
                self.request.user,
                approve=form.is_approval,
                note=form.cleaned_data['moderation_note'],
            )
        except ValidationError as exc:
            messages.error(self.request, ' '.join(exc.messages))
            return redirect(self.object.get_absolute_url())
        except PermissionDenied as exc:
            messages.error(self.request, str(exc))
            return redirect(self.object.get_absolute_url())

        messages.success(self.request, f'"{guide.title}" is now {guide.get_status_display().lower()}.')
        return redirect('learning:review-list')
