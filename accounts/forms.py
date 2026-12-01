from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.files.uploadedfile import UploadedFile
from django.utils.formats import date_format
from django.utils.timezone import localtime

User = get_user_model()

MAX_AVATAR_SIZE_MB = 2


class UniqueEmailMixin:
    """Case-insensitive email uniqueness with a friendly message (backed by a DB constraint)."""

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        duplicates = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email


class RegistrationForm(UniqueEmailMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')
        help_texts = {
            'email': 'Used for account recovery. Never shown publicly.',
        }


class ProfileForm(UniqueEmailMixin, forms.ModelForm):
    # Display-only: not a model field, so it is never written back to the user.
    member_since = forms.CharField(
        label='Member since',
        required=False,
        disabled=True,
        help_text='Set automatically when your account was created.',
    )

    field_order = ('username', 'member_since')

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'bio',
            'avatar',
            'home_country',
        )
        labels = {
            'avatar': 'Profile picture',
        }
        help_texts = {
            'username': 'Usernames cannot be changed.',
            'bio': 'Up to 500 characters.',
        }
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Disabled fields ignore submitted data, so they cannot be tampered with.
        self.fields['username'].disabled = True
        if self.instance.pk:
            self.fields['member_since'].initial = date_format(
                localtime(self.instance.date_joined), 'j F Y, H:i'
            )

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if isinstance(avatar, UploadedFile) and avatar.size > MAX_AVATAR_SIZE_MB * 1024 * 1024:
            raise forms.ValidationError(f'The image must be smaller than {MAX_AVATAR_SIZE_MB} MB.')
        return avatar
