from django import template
from django.utils.html import format_html

from core.models import Difficulty

register = template.Library()

_REGIONAL_INDICATOR_A = 0x1F1E6
_DIFFICULTY_LEVEL = {
    Difficulty.BEGINNER: 1,
    Difficulty.INTERMEDIATE: 2,
    Difficulty.ADVANCED: 3,
}


@register.filter
def flag_emoji(iso_alpha2):
    """Turn an ISO 3166-1 alpha-2 code into its flag emoji: "JP" -> 🇯🇵."""
    code = (iso_alpha2 or '').upper()
    if len(code) != 2 or not code.isascii() or not code.isalpha():
        return ''
    return ''.join(chr(_REGIONAL_INDICATOR_A + ord(char) - ord('A')) for char in code)


@register.filter
def difficulty_label(value):
    """Render a difficulty as a three-dot meter plus its label: ●●○ Intermediate."""
    try:
        difficulty = Difficulty(value)
    except ValueError:
        return ''
    level = _DIFFICULTY_LEVEL[difficulty]
    return format_html(
        '<span class="difficulty difficulty-{}" title="Difficulty: {}">'
        '<span aria-hidden="true">{}</span> {}</span>',
        difficulty.value,
        difficulty.label,
        '●' * level + '○' * (3 - level),
        difficulty.label,
    )


@register.inclusion_tag('partials/_status_badge.html')
def status_badge(obj):
    """Coloured badge for any model with a `status` choice field."""
    return {'status': obj.status, 'label': obj.get_status_display()}
