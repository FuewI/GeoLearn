from django.db import migrations

CATEGORIES = [
    ('Flags', 'flags'),
    ('Architecture', 'architecture'),
    ('Languages', 'languages'),
    ('Countries and Capitals', 'countries-and-capitals'),
    ('Infrastructure', 'infrastructure'),
    ('Nature and Landscapes', 'nature-and-landscapes'),
    ('Culture', 'culture'),
    ('Landmarks', 'landmarks'),
]


def seed_categories(apps, schema_editor):
    Category = apps.get_model('learning', 'Category')
    for name, slug in CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={'name': name})


class Migration(migrations.Migration):

    dependencies = [
        ('learning', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_categories, migrations.RunPython.noop),
    ]
