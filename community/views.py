from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, FormView, ListView
from django.views.generic.detail import SingleObjectMixin

from .forms import ApplicationReviewForm, CreatorApplicationForm
from .models import CreatorApplication, ReviewStatus
from .services import REVIEW_PERMISSION, get_application_block_reason, review_creator_application


class CreatorApplicationCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = CreatorApplication
    form_class = CreatorApplicationForm
    template_name = 'community/application_form.html'
    success_url = reverse_lazy('community:my-applications')
    success_message = 'Your application has been submitted. A moderator will review it soon.'

    def dispatch(self, request, *args, **kwargs):
        # Checked on GET and POST, so the rule holds even for hand-crafted requests.
        if request.user.is_authenticated:
            reason = get_application_block_reason(request.user)
            if reason:
                messages.info(request, reason)
                return redirect('community:my-applications')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.applicant = self.request.user
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            # Two simultaneous submissions: the partial unique constraint wins.
            messages.error(self.request, 'You already have a pending creator application.')
            return redirect('community:my-applications')


class MyApplicationsView(LoginRequiredMixin, ListView):
    template_name = 'community/my_applications.html'
    context_object_name = 'applications'

    def get_queryset(self):
        return (
            CreatorApplication.objects
            .filter(applicant=self.request.user)
            .select_related('reviewed_by')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['block_reason'] = get_application_block_reason(self.request.user)
        return context


class ApplicationReviewListView(PermissionRequiredMixin, ListView):
    permission_required = REVIEW_PERMISSION
    template_name = 'community/review_list.html'
    context_object_name = 'pending_applications'

    def get_queryset(self):
        return (
            CreatorApplication.objects
            .filter(status=ReviewStatus.PENDING)
            .select_related('applicant')
            .order_by('created_at')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recently_reviewed'] = (
            CreatorApplication.objects
            .exclude(status=ReviewStatus.PENDING)
            .select_related('applicant', 'reviewed_by')
            .order_by('-reviewed_at')[:10]
        )
        return context


class ApplicationReviewView(PermissionRequiredMixin, SingleObjectMixin, FormView):
    permission_required = REVIEW_PERMISSION
    form_class = ApplicationReviewForm
    template_name = 'community/review_detail.html'
    context_object_name = 'application'
    success_url = reverse_lazy('community:review-list')

    def get_queryset(self):
        return CreatorApplication.objects.select_related('applicant', 'reviewed_by')

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_own_application'] = self.object.applicant_id == self.request.user.pk
        return context

    def form_valid(self, form):
        try:
            application = review_creator_application(
                self.object,
                self.request.user,
                approve=form.is_approval,
                note=form.cleaned_data['review_note'],
            )
        except ValidationError as exc:
            messages.error(self.request, ' '.join(exc.messages))
            return redirect('community:review-detail', pk=self.object.pk)
        except PermissionDenied as exc:
            messages.error(self.request, str(exc))
            return redirect('community:review-detail', pk=self.object.pk)

        messages.success(
            self.request,
            f'Application from {application.applicant} {application.get_status_display().lower()}.',
        )
        return super().form_valid(form)
