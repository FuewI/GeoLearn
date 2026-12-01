from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from .models import CreatorApplication, ReviewStatus, Suggestion
from .services import can_review_applications, review_creator_application


@admin.register(Suggestion)
class SuggestionAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'suggestion_type', 'status', 'created_at')
    list_filter = ('status', 'suggestion_type')
    search_fields = ('title', 'description', 'author__username')
    list_select_related = ('author',)
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('author', 'reviewed_by')


@admin.register(CreatorApplication)
class CreatorApplicationAdmin(admin.ModelAdmin):
    """Status is read-only here: use the Approve/Reject actions, which also manage the Creator group."""

    list_display = ('applicant', 'status', 'created_at', 'reviewed_by', 'reviewed_at')
    list_filter = ('status',)
    search_fields = ('applicant__username', 'motivation')
    list_select_related = ('applicant', 'reviewed_by')
    fields = (
        'applicant',
        'motivation',
        'portfolio_url',
        'status',
        'review_note',
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    )
    readonly_fields = (
        'applicant',
        'motivation',
        'portfolio_url',
        'status',
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    )
    actions = ('approve_selected', 'reject_selected')

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        readonly = super().get_readonly_fields(request, obj)
        if obj is not None and obj.status != ReviewStatus.PENDING:
            readonly = (*readonly, 'review_note')
        return readonly

    def has_review_permission(self, request):
        return can_review_applications(request.user)

    @admin.action(description='Approve selected applications', permissions=['review'])
    def approve_selected(self, request, queryset):
        self._review(request, queryset, approve=True)

    @admin.action(description='Reject selected applications (uses each review note)', permissions=['review'])
    def reject_selected(self, request, queryset):
        self._review(request, queryset, approve=False)

    def _review(self, request, queryset, *, approve):
        done = 0
        for application in queryset:
            try:
                review_creator_application(application, request.user, approve=approve)
                done += 1
            except (PermissionDenied, ValidationError) as exc:
                reason = ' '.join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
                self.message_user(request, f'{application}: {reason}', messages.WARNING)
        if done:
            verb = 'approved' if approve else 'rejected'
            self.message_user(request, f'{done} application(s) {verb}.', messages.SUCCESS)
