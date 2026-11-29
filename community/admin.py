from django.contrib import admin

from .models import CreatorApplication, Suggestion


class ReviewableAdmin(admin.ModelAdmin):
    list_filter = ('status',)
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('reviewed_by',)


@admin.register(Suggestion)
class SuggestionAdmin(ReviewableAdmin):
    list_display = ('title', 'author', 'suggestion_type', 'status', 'created_at')
    list_filter = ('status', 'suggestion_type')
    search_fields = ('title', 'description', 'author__username')
    list_select_related = ('author',)
    autocomplete_fields = ('author', 'reviewed_by')


@admin.register(CreatorApplication)
class CreatorApplicationAdmin(ReviewableAdmin):
    list_display = ('applicant', 'status', 'created_at', 'reviewed_by', 'reviewed_at')
    search_fields = ('applicant__username', 'motivation')
    list_select_related = ('applicant', 'reviewed_by')
    autocomplete_fields = ('applicant', 'reviewed_by')
