from django.contrib import admin

from .models import Choice, Question, Quiz


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0
    fields = ('order', 'question_type', 'text', 'points')
    ordering = ('order',)
    show_change_link = True


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0
    fields = ('order', 'text', 'image', 'is_correct')
    ordering = ('order',)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'status', 'difficulty', 'guide', 'published_at')
    list_filter = ('status', 'difficulty', 'categories')
    search_fields = ('title', 'description', 'creator__username')
    list_select_related = ('creator', 'guide')
    prepopulated_fields = {'slug': ('title',)}
    autocomplete_fields = ('creator', 'guide')
    filter_horizontal = ('countries', 'categories')
    readonly_fields = ('created_at', 'updated_at')
    inlines = (QuestionInline,)
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'creator', 'description', 'cover_image', 'difficulty', 'guide')}),
        ('Coverage', {'fields': ('categories', 'countries')}),
        ('Moderation', {'fields': ('status', 'moderation_note', 'published_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'quiz', 'question_type', 'points')
    list_filter = ('question_type',)
    search_fields = ('text', 'quiz__title')
    list_select_related = ('quiz',)
    autocomplete_fields = ('quiz',)
    inlines = (ChoiceInline,)
