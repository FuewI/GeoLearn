from django.contrib import admin

from .models import QuizAttempt, UserAnswer


class UserAnswerInline(admin.TabularInline):
    model = UserAnswer
    extra = 0
    can_delete = False
    fields = (
        'question_order', 'question_text', 'selected_choice_text', 'correct_choice_text',
        'is_correct', 'points_awarded', 'max_points', 'answered_at',
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    """Attempts are historical records: viewable, not editable."""

    list_display = ('user', 'quiz', 'status', 'score', 'max_score', 'started_at', 'completed_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'quiz__title')
    list_select_related = ('user', 'quiz')
    readonly_fields = ('user', 'quiz', 'status', 'score', 'max_score', 'started_at', 'completed_at')
    inlines = (UserAnswerInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
