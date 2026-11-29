from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    email = models.EmailField('email address', unique=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True)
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
