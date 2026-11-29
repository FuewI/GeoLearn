from django.db import migrations

CONTINENTS = [
    ('Africa', 'AF', 'africa'),
    ('Antarctica', 'AN', 'antarctica'),
    ('Asia', 'AS', 'asia'),
    ('Europe', 'EU', 'europe'),
    ('North America', 'NA', 'north-america'),
    ('Oceania', 'OC', 'oceania'),
    ('South America', 'SA', 'south-america'),
]


def seed_continents(apps, schema_editor):
    Continent = apps.get_model('geography', 'Continent')
    for name, code, slug in CONTINENTS:
        Continent.objects.get_or_create(code=code, defaults={'name': name, 'slug': slug})


def remove_continents(apps, schema_editor):
    Continent = apps.get_model('geography', 'Continent')
    Continent.objects.filter(code__in=[code for _, code, _ in CONTINENTS], countries__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('geography', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_continents, remove_continents),
    ]
