from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from core.templatetags.geolearn import difficulty_label, flag_emoji
from core.validators import MaxFileSizeValidator


class TemplateFilterTests(SimpleTestCase):
    def test_flag_emoji_converts_iso_codes(self):
        self.assertEqual(flag_emoji('jp'), '🇯🇵')
        self.assertEqual(flag_emoji('BG'), '🇧🇬')

    def test_flag_emoji_ignores_invalid_codes(self):
        for value in ('', None, 'JPN', '1A', 'ÄÖ'):
            self.assertEqual(flag_emoji(value), '')

    def test_difficulty_label_renders_meter_and_escapes_nothing_unsafe(self):
        html = difficulty_label('intermediate')
        self.assertIn('●●○', html)
        self.assertIn('Intermediate', html)
        self.assertEqual(difficulty_label('<script>'), '')


class MaxFileSizeValidatorTests(SimpleTestCase):
    def test_rejects_files_over_the_limit(self):
        validator = MaxFileSizeValidator(1)
        validator(SimpleUploadedFile('ok.png', b'x' * 1024))
        with self.assertRaises(ValidationError):
            validator(SimpleUploadedFile('big.png', b'x' * (1024 * 1024 + 1)))
