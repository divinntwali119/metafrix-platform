import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("repositories", "0004_repository_slug_primary_key"),
        ("users", "0002_repository_slug_fks"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AlterField(
                    model_name="ignoredrepo",
                    name="repo",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="repositories.repository",
                    ),
                ),
            ],
        ),
    ]
