import django.db.models.deletion
from django.db import migrations, models

from apps.repositories.migrations._slug_helpers import remap_repository_foreign_keys


def remap_collaboration_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [
            ("collaborations", "OrganisationRepository", "repository"),
            ("collaborations", "Board", "repo"),
        ],
    )


def restore_collaboration_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        [
            ("collaborations", "OrganisationRepository", "repository"),
            ("collaborations", "Board", "repo"),
        ],
        reverse=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("collaborations", "0003_initial"),
        ("repositories", "0003_repository_slug"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="organisationrepository",
                    name="repository",
                    field=models.ForeignKey(
                        db_constraint=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="organisation_links",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
                migrations.AlterField(
                    model_name="board",
                    name="repo",
                    field=models.OneToOneField(
                        blank=True,
                        db_constraint=False,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="board",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="organisationrepository",
                    name="repository",
                    field=models.ForeignKey(
                        db_constraint=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="organisation_links",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
                migrations.AlterField(
                    model_name="board",
                    name="repo",
                    field=models.OneToOneField(
                        blank=True,
                        db_constraint=False,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="board",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
        migrations.RunPython(
            remap_collaboration_repository_ids,
            restore_collaboration_repository_ids,
        ),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterField(
                    model_name="organisationrepository",
                    name="repository",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="organisation_links",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
                migrations.AlterField(
                    model_name="board",
                    name="repo",
                    field=models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="board",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="organisationrepository",
                    name="repository",
                    field=models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="organisation_links",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
                migrations.AlterField(
                    model_name="board",
                    name="repo",
                    field=models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="board",
                        to="repositories.repository",
                        to_field="slug",
                    ),
                ),
            ],
        ),
    ]
