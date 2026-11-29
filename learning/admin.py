from django.contrib import admin

from .models import Category, Guide, GuideSection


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
    list_display = ('title', 'author', 'status', 'difficulty', 'published_at', 'updated_at')
    list_filter = ('status', 'difficulty', 'categories')
    search_fields = ('title', 'summary', 'author__username')
    list_select_related = ('author',)
    prepopulated_fields = {'slug': ('title',)}
    autocomplete_fields = ('author',)
    filter_horizontal = ('countries', 'categories')
    readonly_fields = ('created_at', 'updated_at')
    inlines = (GuideSectionInline,)
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'author', 'summary', 'cover_image', 'difficulty')}),
        ('Coverage', {'fields': ('categories', 'countries')}),
        ('Moderation', {'fields': ('status', 'moderation_note', 'published_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )
