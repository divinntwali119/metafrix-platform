from django.db import migrations, models

from ._slug_helpers import populate_repository_slugs


class Migration(migrations.Migration):

    dependencies = [
        ("repositories", "0002_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="repository",
            name="slug",
            field=models.SlugField(blank=True, max_length=271, null=True, unique=True),
        ),
        migrations.RunPython(populate_repository_slugs, migrations.RunPython.noop),
    ]
