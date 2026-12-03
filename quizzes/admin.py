from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from .forms import BaseChoiceFormSet, ChoiceForm
from .models import Choice, Question, Quiz
from .services import can_moderate_quizzes, review_quiz


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0
    fields = ('order', 'question_type', 'text', 'points')
    ordering = ('order',)
    show_change_link = True


class ChoiceInline(admin.TabularInline):
    """Uses the same formset as the creator pages, so the choice rules apply here too."""

    model = Choice
    form = ChoiceForm
    formset = BaseChoiceFormSet
    fields = ('text', 'is_correct')
    extra = 4
    max_num = 4
    ordering = ('order',)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Status is read-only: use the Approve/Reject actions so the workflow rules always apply."""

    list_display = ('title', 'creator', 'status', 'difficulty', 'guide', 'published_at', 'updated_at')
    list_filter = ('status', 'difficulty', 'categories')
    search_fields = ('title', 'description', 'creator__username')
    list_select_related = ('creator', 'guide')
    prepopulated_fields = {'slug': ('title',)}
    autocomplete_fields = ('creator', 'guide')
    filter_horizontal = ('countries', 'categories')
    readonly_fields = ('status', 'published_at', 'created_at', 'updated_at')
    inlines = (QuestionInline,)
    actions = ('approve_selected', 'reject_selected')
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'creator', 'description', 'difficulty', 'guide')}),
        ('Cover image', {'fields': ('cover_image', 'image_credit', 'image_source_url')}),
        ('Coverage', {'fields': ('categories', 'countries')}),
        ('Moderation', {'fields': ('status', 'moderation_note', 'published_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def has_review_permission(self, request):
        return can_moderate_quizzes(request.user)

    @admin.action(description='Approve and publish selected quizzes', permissions=['review'])
    def approve_selected(self, request, queryset):
        self._review(request, queryset, approve=True)

    @admin.action(description='Reject / unpublish selected quizzes', permissions=['review'])
    def reject_selected(self, request, queryset):
        self._review(request, queryset, approve=False)

    def _review(self, request, queryset, *, approve):
        done = 0
        for quiz in queryset:
            try:
                review_quiz(quiz, request.user, approve=approve)
                done += 1
            except (PermissionDenied, ValidationError) as exc:
                reason = ' '.join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
                self.message_user(request, f'{quiz}: {reason}', messages.WARNING)
        if done:
            verb = 'published' if approve else 'rejected'
            self.message_user(request, f'{done} quiz(zes) {verb}.', messages.SUCCESS)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'quiz', 'question_type', 'points')
    list_filter = ('question_type',)
    search_fields = ('text', 'quiz__title')
    list_select_related = ('quiz',)
    autocomplete_fields = ('quiz',)
    inlines = (ChoiceInline,)
    fieldsets = (
        (None, {'fields': ('quiz', 'order', 'question_type', 'text', 'explanation', 'points')}),
        ('Image', {'fields': ('image', 'image_alt', 'image_credit', 'image_source_url')}),
    )
