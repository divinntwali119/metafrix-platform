import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("collaborations", "0004_repository_slug_fks"),
        ("repositories", "0004_repository_slug_primary_key"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AlterField(
                    model_name="board",
                    name="repo",
                    field=models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="board",
                        to="repositories.repository",
                    ),
                ),
                migrations.AlterField(
                    model_name="organisationrepository",
                    name="repository",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="organisation_links",
                        to="repositories.repository",
                    ),
                ),
            ],
        ),
    ]
