from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.views.generic import DetailView, ListView

from core.models import PublicationStatus
from learning.services import published_guides
from quizzes.services import published_quizzes, with_card_data as quiz_card_data

from .forms import CountryFilterForm
from .models import City, Country

_PUBLISHED = Q(guides__status=PublicationStatus.PUBLISHED)


def _published_guides_for(country):
    return (
        published_guides()
        .filter(countries=country)
        .select_related('author')
        .prefetch_related('categories', 'countries')
    )


class CountryListView(ListView):
    template_name = 'geography/country_list.html'
    context_object_name = 'countries'
    paginate_by = 12

    def get_queryset(self):
        self.filter_form = CountryFilterForm(self.request.GET)
        queryset = (
            Country.objects
            .select_related('continent')
            .prefetch_related(
                'languages',
                Prefetch('cities', queryset=City.objects.filter(is_capital=True), to_attr='capitals'),
            )
            .annotate(guide_count=Count('guides', filter=_PUBLISHED, distinct=True))
        )
        return self.filter_form.filter(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context


class CountryDetailView(DetailView):
    template_name = 'geography/country_detail.html'
    context_object_name = 'country'

    def get_queryset(self):
        return Country.objects.select_related('continent').prefetch_related('languages')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cities = list(self.object.cities.all())
        context.update(
            capitals=[city for city in cities if city.is_capital],
            cities=cities,
            guides=_published_guides_for(self.object),
            quizzes=quiz_card_data(published_quizzes().filter(countries=self.object)),
        )
        return context


class CityDetailView(DetailView):
    template_name = 'geography/city_detail.html'
    context_object_name = 'city'

    def get_object(self, queryset=None):
        return get_object_or_404(
            City.objects.select_related('country__continent'),
            country__slug=self.kwargs['country_slug'],
            slug=self.kwargs['city_slug'],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        country = self.object.country
        context.update(
            other_cities=country.cities.exclude(pk=self.object.pk),
            guides=_published_guides_for(country)[:6],
        )
        return context
