from django.utils.text import slugify


def unique_slug(model, value, *, exclude_pk=None, fallback='item', **scope):
    """Return a slug based on `value` that is unique for `model` within `scope`."""
    max_length = model._meta.get_field('slug').max_length
    base = slugify(value)[:max_length].strip('-') or fallback
    existing = model._default_manager.filter(**scope)
    if exclude_pk is not None:
        existing = existing.exclude(pk=exclude_pk)

    slug, counter = base, 2
    while existing.filter(slug=slug).exists():
        suffix = f'-{counter}'
        slug = f'{base[:max_length - len(suffix)]}{suffix}'
        counter += 1
    return slug
