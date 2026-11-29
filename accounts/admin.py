from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'home_country', 'is_staff', 'is_active')
    list_filter = BaseUserAdmin.list_filter + ('groups',)
    search_fields = ('username', 'email', 'first_name', 'last_name')
    autocomplete_fields = ('home_country',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile', {'fields': ('bio', 'avatar', 'home_country')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Contact', {'fields': ('email',)}),
    )
