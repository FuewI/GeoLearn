from django import template

register = template.Library()


@register.filter
def percent(value):
    """0.8333 -> "83%". None (nothing answered yet) -> "–"."""
    if value is None or value == '':
        return '–'
    try:
        return f'{round(float(value) * 100)}%'
    except (TypeError, ValueError):
        return '–'


@register.filter
def ratio(part, whole):
    """Share of `part` in `whole` (0–1), for use with |percent. None if whole is 0."""
    try:
        return int(part) / int(whole) if int(whole) else None
    except (TypeError, ValueError):
        return None


@register.filter
def duration(value):
    """timedelta -> "1 h 4 min", "3 min 05 s" or "42 s"."""
    if value is None:
        return '–'
    seconds = max(int(value.total_seconds()), 0)
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    if hours:
        return f'{hours} h {minutes} min'
    if minutes:
        return f'{minutes} min {seconds:02d} s'
    return f'{seconds} s'


@register.inclusion_tag('partials/_progress_bar.html')
def progress_bar(value, maximum, label=''):
    """Accessible progress bar: <progress> plus a visible text label."""
    try:
        value, maximum = int(value or 0), int(maximum or 0)
    except (TypeError, ValueError):
        value, maximum = 0, 0
    return {'value': min(value, maximum), 'maximum': maximum, 'label': label}
