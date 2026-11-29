from django.contrib import admin

from .models import City, Continent, Country


@admin.register(Continent)
class ContinentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ('name', 'iso_alpha2', 'iso_alpha3', 'continent')
    list_filter = ('continent',)
    search_fields = ('name', 'iso_alpha2', 'iso_alpha3')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'is_capital', 'population')
    list_filter = ('is_capital', 'country__continent')
    search_fields = ('name', 'country__name')
    list_select_related = ('country',)
    autocomplete_fields = ('country',)
    prepopulated_fields = {'slug': ('name',)}
