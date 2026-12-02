from django import forms
from django.db.models import Q

from .models import Continent


class CountryFilterForm(forms.Form):
    SORT_CHOICES = [
        ('name', 'Name A–Z'),
        ('-name', 'Name Z–A'),
    ]

    q = forms.CharField(
        label='Search',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Country name or ISO code', 'type': 'search'}),
    )
    continent = forms.ModelChoiceField(
        queryset=Continent.objects.all(),
        required=False,
        to_field_name='slug',
        empty_label='All continents',
    )
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)

    def filter(self, queryset):
        # Invalid values (e.g. a tampered continent slug) are simply ignored.
        self.is_valid()
        data = getattr(self, 'cleaned_data', {})

        query = data.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) | Q(iso_alpha2__iexact=query) | Q(iso_alpha3__iexact=query)
            )
        if data.get('continent'):
            queryset = queryset.filter(continent=data['continent'])
        return queryset.order_by(data.get('sort') or 'name')
