from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q


class Continent(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(
        max_length=2,
        unique=True,
        validators=[RegexValidator(r'^[A-Z]{2}$', 'Use a two-letter uppercase code, e.g. EU.')],
    )
    slug = models.SlugField(max_length=60, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Country(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    iso_alpha2 = models.CharField(
        'ISO 3166-1 alpha-2',
        max_length=2,
        unique=True,
        validators=[RegexValidator(r'^[A-Z]{2}$', 'Use a two-letter uppercase code, e.g. BG.')],
    )
    iso_alpha3 = models.CharField(
        'ISO 3166-1 alpha-3',
        max_length=3,
        unique=True,
        validators=[RegexValidator(r'^[A-Z]{3}$', 'Use a three-letter uppercase code, e.g. BGR.')],
    )
    continent = models.ForeignKey(
        Continent,
        on_delete=models.PROTECT,
        related_name='countries',
        help_text='Primary continent (transcontinental countries use their main one).',
    )
    flag_image = models.ImageField(upload_to='flags/', blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'countries'
        constraints = [
            models.CheckConstraint(
                condition=Q(iso_alpha2__regex=r'^[A-Z]{2}$'),
                name='geography_country_iso_alpha2_format',
            ),
            models.CheckConstraint(
                condition=Q(iso_alpha3__regex=r'^[A-Z]{3}$'),
                name='geography_country_iso_alpha3_format',
            ),
        ]

    def __str__(self):
        return self.name


class City(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110)
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name='cities')
    is_capital = models.BooleanField(default=False)
    population = models.PositiveIntegerField(null=True, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )

    class Meta:
        ordering = ['country__name', 'name']
        verbose_name_plural = 'cities'
        constraints = [
            models.UniqueConstraint(fields=['country', 'name'], name='geography_city_unique_name_per_country'),
            models.UniqueConstraint(fields=['country', 'slug'], name='geography_city_unique_slug_per_country'),
            models.CheckConstraint(
                condition=Q(latitude__isnull=True) | Q(latitude__gte=-90, latitude__lte=90),
                name='geography_city_latitude_range',
            ),
            models.CheckConstraint(
                condition=Q(longitude__isnull=True) | Q(longitude__gte=-180, longitude__lte=180),
                name='geography_city_longitude_range',
            ),
            models.CheckConstraint(
                condition=(
                    Q(latitude__isnull=True, longitude__isnull=True)
                    | Q(latitude__isnull=False, longitude__isnull=False)
                ),
                name='geography_city_coordinates_both_or_neither',
                violation_error_message='Provide both latitude and longitude, or neither.',
            ),
        ]

    def __str__(self):
        return f'{self.name}, {self.country}'
