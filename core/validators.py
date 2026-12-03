from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible

AVATAR_MAX_MB = 2
FLAG_MAX_MB = 1
CONTENT_IMAGE_MAX_MB = 5


@deconstructible
class MaxFileSizeValidator:
    def __init__(self, max_mb):
        self.max_mb = max_mb

    def __call__(self, file):
        try:
            size = file.size
        except (OSError, ValueError):
            # Stored file missing on disk: nothing to measure, not a user error.
            return
        if size > self.max_mb * 1024 * 1024:
            raise ValidationError(
                'The file must be smaller than %(max_mb)s MB.',
                code='file_too_large',
                params={'max_mb': self.max_mb},
            )

    def __eq__(self, other):
        return isinstance(other, MaxFileSizeValidator) and self.max_mb == other.max_mb


IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp']


def content_image_validators():
    """Validators for uploaded educational images (type and size)."""
    return [FileExtensionValidator(IMAGE_EXTENSIONS), MaxFileSizeValidator(CONTENT_IMAGE_MAX_MB)]
