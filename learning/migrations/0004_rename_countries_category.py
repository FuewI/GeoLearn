from django.db import migrations


def rename_forward(apps, schema_editor):
    Category = apps.get_model('learning', 'Category')
    Category.objects.filter(slug='countries-and-cities').update(
        name='Countries and Capitals',
        slug='countries-and-capitals',
    )


def rename_backward(apps, schema_editor):
    Category = apps.get_model('learning', 'Category')
    Category.objects.filter(slug='countries-and-capitals').update(
        name='Countries and Cities',
        slug='countries-and-cities',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('learning', '0003_guide_image_credit_guide_image_source_url_and_more'),
    ]

    operations = [
        migrations.RunPython(rename_forward, rename_backward),
    ]
