from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from geography.models import City, Continent, Country, Language
from learning.models import Category, Guide

User = get_user_model()


class GeographyTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        europe = Continent.objects.get(code='EU')
        asia = Continent.objects.get(code='AS')
        cls.bulgarian = Language.objects.create(name='Bulgarian', code='bg')
        cls.bulgaria = Country.objects.create(
            name='Bulgaria', slug='bulgaria', iso_alpha2='BG', iso_alpha3='BGR', continent=europe,
            description='A Balkan country on the Black Sea.',
        )
        cls.bulgaria.languages.add(cls.bulgarian)
        cls.japan = Country.objects.create(
            name='Japan', slug='japan', iso_alpha2='JP', iso_alpha3='JPN', continent=asia,
        )
        cls.sofia = City.objects.create(name='Sofia', slug='sofia', country=cls.bulgaria, is_capital=True)
        cls.plovdiv = City.objects.create(name='Plovdiv', slug='plovdiv', country=cls.bulgaria)
        cls.kyoto = City.objects.create(name='Kyoto', slug='kyoto', country=cls.japan)

        author = User.objects.create_user('author', 'author@example.com', 'x')
        cls.published = Guide.objects.create(
            author=author, title='Bulgarian Cyrillic', summary='s' * 20,
            status='published', published_at=timezone.now(),
        )
        cls.published.countries.add(cls.bulgaria)
        cls.draft = Guide.objects.create(author=author, title='Secret Bulgarian Draft', summary='s' * 20)
        cls.draft.countries.add(cls.bulgaria)


class CountryListTests(GeographyTestData):
    url = reverse('geography:country-list')

    def names(self, response):
        return [country.name for country in response.context['countries']]

    def test_lists_all_countries_alphabetically(self):
        self.assertEqual(self.names(self.client.get(self.url)), ['Bulgaria', 'Japan'])

    def test_search_by_name_and_iso_code(self):
        self.assertEqual(self.names(self.client.get(self.url, {'q': 'bulg'})), ['Bulgaria'])
        self.assertEqual(self.names(self.client.get(self.url, {'q': 'jpn'})), ['Japan'])

    def test_filter_by_continent(self):
        response = self.client.get(self.url, {'continent': 'asia'})

        self.assertEqual(self.names(response), ['Japan'])

    def test_sort_descending(self):
        self.assertEqual(self.names(self.client.get(self.url, {'sort': '-name'})), ['Japan', 'Bulgaria'])

    def test_invalid_filter_values_are_ignored(self):
        response = self.client.get(self.url, {'continent': 'atlantis', 'sort': 'DROP TABLE'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.names(response), ['Bulgaria', 'Japan'])

    def test_empty_state_when_nothing_matches(self):
        response = self.client.get(self.url, {'q': 'zzz'})

        self.assertContains(response, 'No countries match your search.')


class CountryDetailTests(GeographyTestData):
    def test_shows_capital_languages_cities_and_only_published_guides(self):
        response = self.client.get(self.bulgaria.get_absolute_url())

        self.assertEqual(response.context['capitals'], [self.sofia])
        self.assertContains(response, 'Bulgarian')
        self.assertContains(response, self.plovdiv.get_absolute_url())
        self.assertContains(response, 'Bulgarian Cyrillic')
        self.assertNotContains(response, 'Secret Bulgarian Draft')

    def test_flag_falls_back_to_emoji_without_image(self):
        response = self.client.get(self.japan.get_absolute_url())

        self.assertContains(response, 'flag-fallback')
        self.assertContains(response, '🇯🇵')


class CityDetailTests(GeographyTestData):
    def test_city_page_links_back_to_country(self):
        response = self.client.get(self.plovdiv.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.bulgaria.get_absolute_url())
        self.assertContains(response, self.sofia.get_absolute_url())

    def test_city_must_belong_to_country_in_url(self):
        url = reverse('geography:city-detail', kwargs={'country_slug': 'japan', 'city_slug': 'sofia'})

        self.assertEqual(self.client.get(url).status_code, 404)


class CategoryPageTests(GeographyTestData):
    def test_category_detail_lists_only_published_guides(self):
        flags = Category.objects.get(slug='flags')
        self.published.categories.add(flags)
        self.draft.categories.add(flags)

        response = self.client.get(flags.get_absolute_url())

        self.assertEqual(list(response.context['guides']), [self.published])

    def test_category_list_comes_from_database(self):
        Category.objects.create(name='Road Signs', slug='road-signs')

        response = self.client.get(reverse('learning:category-list'))

        self.assertContains(response, 'Road Signs')
        self.assertContains(response, 'Countries and Capitals')
