from django import forms
from django.db.models import Max
from django.forms import BaseInlineFormSet, inlineformset_factory

from core.models import PublicationStatus
from learning.forms import GuideFilterForm, GuideReviewForm

from .models import MAX_CHOICES, MAX_POINTS, Choice, Question, Quiz
from .services import get_choice_problems, guides_available_to

MAX_QUIZ_COUNTRIES = 10
IMAGE_HELP = 'JPG, PNG or WebP, smaller than 5 MB. Only use images you are allowed to reuse.'


class QuizFilterForm(GuideFilterForm):
    """Same filters and sort options as the guide list (title, category, country, difficulty)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['q'].widget.attrs['placeholder'] = 'Search quizzes by title'


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = (
            'title',
            'description',
            'difficulty',
            'categories',
            'countries',
            'guide',
            'cover_image',
            'image_credit',
            'image_source_url',
        )
        labels = {
            'description': 'Short description',
            'guide': 'Related guide',
            'image_credit': 'Cover image credit',
            'image_source_url': 'Cover image source',
        }
        help_texts = {
            'description': 'One or two sentences shown on quiz cards (20–500 characters).',
            'categories': 'Choose at least one.',
            'countries': f'Optional, up to {MAX_QUIZ_COUNTRIES}. Hold Ctrl (Cmd on Mac) to select several.',
            'guide': 'Optional. A published guide (or one of your own) that teaches what this quiz tests.',
            'cover_image': IMAGE_HELP,
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. European Flags'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'What will players practise?'}),
            'categories': forms.CheckboxSelectMultiple,
            'countries': forms.SelectMultiple(attrs={'size': 8}),
            'image_credit': forms.TextInput(attrs={'placeholder': 'Photo: Jane Doe, CC BY-SA 4.0'}),
            'image_source_url': forms.URLInput(attrs={'placeholder': 'https://commons.wikimedia.org/...'}),
        }
        error_messages = {
            'categories': {'required': 'Choose at least one category.'},
            'guide': {'invalid_choice': 'Choose one of your own guides or a published guide.'},
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Tampered ids outside this queryset fail validation ("valid ownership relationships").
        self.fields['guide'].queryset = guides_available_to(user)
        self.fields['guide'].empty_label = 'No related guide'

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 5:
            raise forms.ValidationError('The title must be at least 5 characters long.')
        return title

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 20:
            raise forms.ValidationError('The description must be at least 20 characters long.')
        if len(description) > 500:
            raise forms.ValidationError('Keep the description under 500 characters.')
        return description

    def clean_countries(self):
        countries = self.cleaned_data['countries']
        if len(countries) > MAX_QUIZ_COUNTRIES:
            raise forms.ValidationError(f'Choose at most {MAX_QUIZ_COUNTRIES} countries.')
        return countries


class QuizEditForm(QuizForm):
    # Display-only, never saved: creator and status are decided on the server.
    creator = forms.CharField(label='Creator', required=False, disabled=True)
    status = forms.CharField(label='Status', required=False, disabled=True)

    field_order = ('creator', 'status')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['creator'].initial = self.instance.creator.username
        self.fields['status'].initial = self.instance.get_status_display()
        if self.instance.status != PublicationStatus.DRAFT:
            self.fields['status'].help_text = (
                'Saving changes moves this quiz back to Draft. Submit it again for review when you are ready.'
            )


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = (
            'question_type',
            'order',
            'text',
            'image',
            'image_alt',
            'image_credit',
            'image_source_url',
            'explanation',
            'points',
        )
        labels = {
            'question_type': 'Answer format',
            'order': 'Position',
            'text': 'Question',
            'image': 'Image (optional)',
            'image_credit': 'Image credit',
            'explanation': 'Explanation',
        }
        help_texts = {
            'question_type': 'True or false questions use exactly two choices (e.g. "True" and "False").',
            'order': 'Questions are asked in ascending order. Each position can be used once per quiz.',
            'text': 'For flag, architecture or writing-system questions, add an image and ask about it.',
            'image': IMAGE_HELP,
            'image_alt': 'Required with an image. Describe it without giving the answer away.',
            'explanation': 'Shown after answering. Teach why the answer is correct, not just that it is.',
            'points': f'Between 1 and {MAX_POINTS}.',
        }
        widgets = {
            'text': forms.Textarea(attrs={'rows': 2, 'placeholder': 'e.g. Which country uses the displayed flag?'}),
            'image_alt': forms.TextInput(attrs={'placeholder': 'e.g. Flag with three horizontal bands'}),
            'image_credit': forms.TextInput(attrs={'placeholder': 'Photo: Jane Doe, CC BY-SA 4.0'}),
            'image_source_url': forms.URLInput(attrs={'placeholder': 'https://commons.wikimedia.org/...'}),
            'explanation': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'e.g. Dutch canal houses are narrow and tall, with brick facades and decorative gables...',
            }),
        }
        error_messages = {
            'points': {
                'min_value': 'Points must be at least 1.',
                'max_value': f'Points cannot be more than {MAX_POINTS}.',
            },
            'order': {'min_value': 'The position must be 1 or higher.'},
        }

    def __init__(self, *args, quiz, **kwargs):
        super().__init__(*args, **kwargs)
        self.quiz = quiz
        if self.instance.pk is None:
            last = quiz.questions.aggregate(last=Max('order'))['last'] or 0
            self.fields['order'].initial = last + 1

    def clean_order(self):
        order = self.cleaned_data['order']
        if self.quiz.questions.filter(order=order).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                f'Position {order} is already used by another question in this quiz. Choose a different number.'
            )
        return order

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if len(text) < 5:
            raise forms.ValidationError('The question must be at least 5 characters long.')
        return text

    def clean_explanation(self):
        explanation = self.cleaned_data['explanation'].strip()
        if len(explanation) < 20:
            raise forms.ValidationError('The explanation must be at least 20 characters long, so it teaches something.')
        return explanation


class ChoiceForm(forms.ModelForm):
    class Meta:
        model = Choice
        fields = ('text', 'is_correct')
        labels = {'text': 'Answer', 'is_correct': 'Correct'}
        widgets = {'text': forms.TextInput(attrs={'placeholder': 'Answer choice'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The model allows image-only choices; the creator forms are text-only for now.
        self.fields['text'].required = True
        self.fields['text'].error_messages['required'] = 'Write the answer, or tick “Delete” to remove this choice.'

    def _get_validation_exclusions(self):
        # A single form would check "one correct choice per question" against the
        # rows still in the database, which blocks moving the correct answer to
        # another choice. The formset validates the whole collection instead.
        exclude = super()._get_validation_exclusions()
        exclude.add('is_correct')
        return exclude


class BaseChoiceFormSet(BaseInlineFormSet):
    """Answer choices edited together with their question.

    Validation looks at the whole collection (count, duplicates, exactly one
    correct answer), which a single ChoiceForm cannot do. The question type is
    read from `self.instance`, so the question form must be validated first.
    Every form is bound to `self.instance`, and existing choices are looked up
    only among that question's choices, so a tampered id from another question
    is rejected instead of being moved across.
    """

    def kept_forms(self):
        """Forms that will exist after saving, in display order."""
        kept = []
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            if form.instance.pk is None and not form.has_changed():
                continue  # untouched blank extra form
            kept.append(form)
        return kept

    def clean(self):
        super().clean()
        # An existing row whose id is not one of this question's choices (tampered,
        # or deleted meanwhile) would otherwise be silently treated as a new choice.
        if any(form.instance.pk is None for form in self.initial_forms):
            raise forms.ValidationError(
                'The answer choices changed while you were editing. Reload the page and try again.'
            )
        if any(self.errors):
            return
        minimum, maximum = self.instance.allowed_choice_range
        choices = [(form.cleaned_data['text'], form.cleaned_data['is_correct']) for form in self.kept_forms()]
        problems = get_choice_problems(self.instance.get_question_type_display(), minimum, maximum, choices)
        if problems:
            raise forms.ValidationError(problems)

    def save(self, commit=True):
        """Delete removed choices, then save the rest numbered 1, 2, 3...

        Previous correct flags are cleared first, so moving the correct answer
        from one choice to another never trips the "one correct choice per
        question" database constraint halfway through. Call inside a transaction.
        """
        if not commit:
            raise ValueError('Choices are saved together with their question; commit=False is not supported.')
        self.new_objects, self.changed_objects, self.deleted_objects = [], [], []

        for form in self.deleted_forms:
            if form.instance.pk is not None:
                self.deleted_objects.append(form.instance)
                form.instance.delete()

        self.instance.choices.filter(is_correct=True).update(is_correct=False)

        # Existing choices come first in ascending order, so renumbering never collides.
        for position, form in enumerate(self.kept_forms(), start=1):
            is_new = form.instance.pk is None
            choice = form.save(commit=False)
            choice.question = self.instance
            choice.order = position
            choice.save()
            if is_new:
                self.new_objects.append(choice)
            elif form.has_changed():
                self.changed_objects.append((choice, form.changed_data))
        return self.new_objects + [choice for choice, _ in self.changed_objects]


ChoiceFormSet = inlineformset_factory(
    Question,
    Choice,
    form=ChoiceForm,
    formset=BaseChoiceFormSet,
    extra=MAX_CHOICES,
    max_num=MAX_CHOICES,
    validate_max=True,
    can_delete=True,
)


class QuizReviewForm(GuideReviewForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['moderation_note'].label = 'Note to the creator'
        self.fields['moderation_note'].help_text = 'Optional. Shown to the creator on their dashboard.'
