import django.db.models.deletion
from django.db import migrations, models

from apps.repositories.migrations._slug_helpers import remap_repository_foreign_keys


def remap_post_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [("posts", "Post", "repository")],
    )


def restore_post_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [("posts", "Post", "repository")],
        reverse=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("posts", "0002_initial"),
        ("repositories", "0003_repository_slug"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="post",
                    name="repository",
                    field=models.ForeignKey(
                        blank=True,
                        db_constraint=False,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="social_posts",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="post",
                    name="repository",
                    field=models.ForeignKey(
                        blank=True,
                        db_constraint=False,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="social_posts",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
        migrations.RunPython(remap_post_repository_ids, restore_post_repository_ids),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="post",
                    name="repository",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="social_posts",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="post",
                    name="repository",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="social_posts",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
    ]
