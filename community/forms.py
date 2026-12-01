from django import forms

from .models import CreatorApplication


class CreatorApplicationForm(forms.ModelForm):
    class Meta:
        model = CreatorApplication
        # Only user-supplied fields: applicant, status and review data are set server-side.
        fields = ('motivation', 'portfolio_url')
        labels = {
            'motivation': 'Why do you want to become a creator?',
            'portfolio_url': 'Portfolio or website (optional)',
        }
        help_texts = {
            'motivation': 'At least 100 characters. Tell us about your geography knowledge '
                          'and what you would like to teach.',
        }
        widgets = {
            'motivation': forms.Textarea(attrs={'rows': 6}),
        }


class ApplicationReviewForm(forms.Form):
    APPROVE = 'approve'
    REJECT = 'reject'

    decision = forms.ChoiceField(
        choices=[
            (APPROVE, 'Approve and add the applicant to the Creator group'),
            (REJECT, 'Reject'),
        ],
        widget=forms.RadioSelect,
    )
    review_note = forms.CharField(
        label='Note to the applicant',
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text='Optional. Shown to the applicant, e.g. the reason for a rejection.',
    )

    @property
    def is_approval(self):
        return self.cleaned_data['decision'] == self.APPROVE
