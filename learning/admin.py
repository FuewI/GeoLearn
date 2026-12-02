from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from .models import Category, Guide, GuideSection
from .services import can_moderate_guides, review_guide


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class GuideSectionInline(admin.StackedInline):
    model = GuideSection
    extra = 0
    ordering = ('order',)


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    """Status is read-only: use the Approve/Reject actions so the workflow rules always apply."""

    list_display = ('title', 'author', 'status', 'difficulty', 'published_at', 'updated_at')
    list_filter = ('status', 'difficulty', 'categories')
    search_fields = ('title', 'summary', 'author__username')
    list_select_related = ('author',)
    prepopulated_fields = {'slug': ('title',)}
    autocomplete_fields = ('author',)
    filter_horizontal = ('countries', 'categories')
    readonly_fields = ('status', 'published_at', 'created_at', 'updated_at')
    inlines = (GuideSectionInline,)
    actions = ('approve_selected', 'reject_selected')
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'author', 'summary', 'difficulty')}),
        ('Cover image', {'fields': ('cover_image', 'image_credit', 'image_source_url')}),
        ('Coverage', {'fields': ('categories', 'countries')}),
        ('Moderation', {'fields': ('status', 'moderation_note', 'published_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def has_review_permission(self, request):
        return can_moderate_guides(request.user)

    @admin.action(description='Approve and publish selected guides', permissions=['review'])
    def approve_selected(self, request, queryset):
        self._review(request, queryset, approve=True)

    @admin.action(description='Reject / unpublish selected guides', permissions=['review'])
    def reject_selected(self, request, queryset):
        self._review(request, queryset, approve=False)

    def _review(self, request, queryset, *, approve):
        done = 0
        for guide in queryset:
            try:
                review_guide(guide, request.user, approve=approve)
                done += 1
            except (PermissionDenied, ValidationError) as exc:
                reason = ' '.join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
                self.message_user(request, f'{guide}: {reason}', messages.WARNING)
        if done:
            verb = 'published' if approve else 'rejected'
            self.message_user(request, f'{done} guide(s) {verb}.', messages.SUCCESS)
