from django import forms

from learning.models import Category


class AnswerForm(forms.Form):
    """One question's answer choices.

    Only choice ids and texts reach the page; whether a choice is correct is
    never rendered. `question` tells the server which question the player saw,
    so a stale tab cannot answer a different question than the current one.
    """

    question = forms.IntegerField(widget=forms.HiddenInput)
    choice = forms.ModelChoiceField(
        queryset=None,
        widget=forms.RadioSelect,
        empty_label=None,
        error_messages={
            'required': 'Choose an answer before submitting.',
            'invalid_choice': 'Choose one of the answers shown for this question.',
        },
    )

    def __init__(self, *args, question, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['question'].initial = question.pk
        self.fields['choice'].queryset = question.choices.all()
        self.fields['choice'].label = 'Your answer'
        self.fields['choice'].label_from_instance = lambda choice: choice.text


class HistoryFilterForm(forms.Form):
    SORT_ORDERING = {
        'newest': ('-completed_at',),
        'oldest': ('completed_at',),
        'score': ('-score', '-completed_at'),
        'accuracy': ('-score_ratio', '-completed_at'),
    }
    SORT_CHOICES = [
        ('newest', 'Newest first'),
        ('oldest', 'Oldest first'),
        ('score', 'Highest score'),
        ('accuracy', 'Best percentage'),
    ]

    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        to_field_name='slug',
        empty_label='All categories',
    )
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)

    def filter(self, queryset):
        self.is_valid()
        data = getattr(self, 'cleaned_data', {})
        if data.get('category'):
            queryset = queryset.filter(quiz__categories=data['category'])
        return queryset.order_by(*self.SORT_ORDERING[data.get('sort') or 'newest'])
