from django.urls import path

from . import views

app_name = 'geography'

urlpatterns = [
    path('countries/', views.CountryListView.as_view(), name='country-list'),
    path('countries/<slug:slug>/', views.CountryDetailView.as_view(), name='country-detail'),
    path(
        'countries/<slug:country_slug>/cities/<slug:city_slug>/',
        views.CityDetailView.as_view(),
        name='city-detail',
    ),
]
