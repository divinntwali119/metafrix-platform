import django.db.models.deletion
from django.db import migrations, models

from apps.repositories.migrations._slug_helpers import remap_repository_foreign_keys


def remap_ignored_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [("users", "IgnoredRepo", "repo")],
    )


def restore_ignored_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [("users", "IgnoredRepo", "repo")],
        reverse=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("repositories", "0003_repository_slug"),
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="ignoredrepo",
                    name="repo",
                    field=models.ForeignKey(
                        db_constraint=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="ignoredrepo",
                    name="repo",
                    field=models.ForeignKey(
                        db_constraint=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
        migrations.RunPython(remap_ignored_repository_ids, restore_ignored_repository_ids),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="ignoredrepo",
                    name="repo",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="ignoredrepo",
                    name="repo",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
    ]
