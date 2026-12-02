from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower
from django.utils.functional import cached_property

from core.validators import AVATAR_MAX_MB, MaxFileSizeValidator

from .roles import CREATOR_GROUP, MODERATOR_GROUP


class User(AbstractUser):
    email = models.EmailField('email address', unique=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        validators=[MaxFileSizeValidator(AVATAR_MAX_MB)],
    )
    home_country = models.ForeignKey(
        'geography.Country',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='residents',
    )

    class Meta(AbstractUser.Meta):
        ordering = ['username']
        constraints = [
            models.UniqueConstraint(
                Lower('email'),
                name='accounts_user_email_ci_unique',
                violation_error_message='A user with this email address already exists.',
            ),
        ]

    def __str__(self):
        return self.username

    @cached_property
    def group_names(self):
        return set(self.groups.values_list('name', flat=True))

    @property
    def is_creator(self):
        return self.is_superuser or CREATOR_GROUP in self.group_names

    @property
    def is_moderator(self):
        return self.is_superuser or MODERATOR_GROUP in self.group_names

    @property
    def role_labels(self):
        labels = []
        if self.is_superuser:
            labels.append('Administrator')
        if MODERATOR_GROUP in self.group_names:
            labels.append('Moderator')
        if CREATOR_GROUP in self.group_names:
            labels.append('Creator')
        return labels or ['Learner']
