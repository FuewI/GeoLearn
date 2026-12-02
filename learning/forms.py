from django import forms
from django.db.models import F, Max

from core.models import Difficulty
from geography.models import Country

from .models import Category, Guide, GuideSection

MAX_GUIDE_COUNTRIES = 10


class GuideFilterForm(forms.Form):
    SORT_ORDERING = {
        'newest': (F('published_at').desc(nulls_last=True), 'title'),
        'oldest': (F('published_at').asc(nulls_last=True), 'title'),
        'title': ('title',),
        '-title': ('-title',),
    }
    SORT_CHOICES = [
        ('newest', 'Newest first'),
        ('oldest', 'Oldest first'),
        ('title', 'Title A–Z'),
        ('-title', 'Title Z–A'),
    ]

    q = forms.CharField(
        label='Search',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Search guides by title', 'type': 'search'}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        to_field_name='slug',
        empty_label='All categories',
    )
    country = forms.ModelChoiceField(
        queryset=Country.objects.all(),
        required=False,
        to_field_name='slug',
        empty_label='All countries',
    )
    difficulty = forms.ChoiceField(
        choices=[('', 'Any difficulty'), *Difficulty.choices],
        required=False,
    )
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)

    def filter(self, queryset):
        # Invalid values (e.g. tampered slugs) are ignored rather than causing errors.
        self.is_valid()
        data = getattr(self, 'cleaned_data', {})

        query = data.get('q', '').strip()
        if query:
            queryset = queryset.filter(title__icontains=query)
        if data.get('category'):
            queryset = queryset.filter(categories=data['category'])
        if data.get('country'):
            queryset = queryset.filter(countries=data['country'])
        if data.get('difficulty'):
            queryset = queryset.filter(difficulty=data['difficulty'])
        return queryset.order_by(*self.SORT_ORDERING[data.get('sort') or 'newest'])


class GuideForm(forms.ModelForm):
    class Meta:
        model = Guide
        fields = (
            'title',
            'summary',
            'difficulty',
            'categories',
            'countries',
            'cover_image',
            'image_credit',
            'image_source_url',
        )
        labels = {
            'summary': 'Short description',
            'image_credit': 'Cover image credit',
            'image_source_url': 'Cover image source',
        }
        help_texts = {
            'summary': 'One or two sentences shown on guide cards (20–300 characters).',
            'categories': 'Choose at least one.',
            'countries': f'Optional, up to {MAX_GUIDE_COUNTRIES}. Hold Ctrl (Cmd on Mac) to select several.',
            'cover_image': 'JPG, PNG or WebP, smaller than 5 MB. Only use images you are allowed to reuse.',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Recognising Dutch Architecture'}),
            'summary': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'What will readers learn to recognise?',
            }),
            'categories': forms.CheckboxSelectMultiple,
            'countries': forms.SelectMultiple(attrs={'size': 8}),
            'image_credit': forms.TextInput(attrs={'placeholder': 'Photo: Jane Doe, CC BY-SA 4.0'}),
            'image_source_url': forms.URLInput(attrs={'placeholder': 'https://commons.wikimedia.org/...'}),
        }
        error_messages = {
            'categories': {'required': 'Choose at least one category.'},
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 5:
            raise forms.ValidationError('The title must be at least 5 characters long.')
        return title

    def clean_summary(self):
        summary = self.cleaned_data['summary'].strip()
        if len(summary) < 20:
            raise forms.ValidationError('The description must be at least 20 characters long.')
        return summary

    def clean_countries(self):
        countries = self.cleaned_data['countries']
        if len(countries) > MAX_GUIDE_COUNTRIES:
            raise forms.ValidationError(f'Choose at most {MAX_GUIDE_COUNTRIES} countries.')
        return countries


class GuideEditForm(GuideForm):
    # Display-only fields. They are not in Meta.fields, so they are never saved;
    # ownership and status are decided on the server, not by the form.
    author = forms.CharField(label='Author', required=False, disabled=True)
    status = forms.CharField(label='Status', required=False, disabled=True)

    field_order = ('author', 'status')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['author'].initial = self.instance.author.username
        self.fields['status'].initial = self.instance.get_status_display()
        if self.instance.status != 'draft':
            self.fields['status'].help_text = (
                'Saving changes moves this guide back to Draft. Submit it again for review when you are ready.'
            )


class GuideSectionForm(forms.ModelForm):
    class Meta:
        model = GuideSection
        fields = ('order', 'title', 'body', 'image', 'image_alt', 'image_credit', 'image_source_url')
        labels = {
            'order': 'Position',
            'title': 'Heading',
            'body': 'Content',
            'image': 'Image (optional)',
            'image_credit': 'Image credit',
        }
        help_texts = {
            'order': 'Sections are shown in ascending order. Each position can be used once per guide.',
            'title': 'Optional, but helps readers scan the guide.',
            'image': 'JPG, PNG or WebP, smaller than 5 MB. Only use images you are allowed to reuse.',
            'image_alt': 'Required when adding an image.',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Gables and hoisting beams'}),
            'body': forms.Textarea(attrs={'rows': 10, 'placeholder': 'Explain what to look for and why.'}),
            'image_alt': forms.TextInput(attrs={'placeholder': 'e.g. Row of narrow canal houses with step gables'}),
            'image_credit': forms.TextInput(attrs={'placeholder': 'Photo: Jane Doe, CC BY-SA 4.0'}),
            'image_source_url': forms.URLInput(attrs={'placeholder': 'https://commons.wikimedia.org/...'}),
        }

    def __init__(self, *args, guide, **kwargs):
        super().__init__(*args, **kwargs)
        self.guide = guide
        if self.instance.pk is None:
            last = guide.sections.aggregate(last=Max('order'))['last'] or 0
            self.fields['order'].initial = last + 1

    def clean_order(self):
        order = self.cleaned_data['order']
        taken = self.guide.sections.filter(order=order).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError(
                f'Position {order} is already used by another section of this guide. Choose a different number.'
            )
        return order

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if len(body) < 20:
            raise forms.ValidationError('The content must be at least 20 characters long.')
        return body


class GuideReviewForm(forms.Form):
    APPROVE = 'approve'
    REJECT = 'reject'

    decision = forms.ChoiceField(
        choices=[(APPROVE, 'Approve and publish'), (REJECT, 'Reject / unpublish')],
        widget=forms.RadioSelect,
    )
    moderation_note = forms.CharField(
        label='Note to the author',
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'What should the author change?'}),
        help_text='Optional. Shown to the author on their dashboard.',
    )

    @property
    def is_approval(self):
        return self.cleaned_data['decision'] == self.APPROVE
