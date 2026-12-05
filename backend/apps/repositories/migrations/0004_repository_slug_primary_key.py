import django.db.models.deletion
from django.db import migrations, models

from ._slug_helpers import remap_repository_foreign_keys


_REPOSITORY_RELATIONS = [
    ("repositories", "RepositorySettings", "repo"),
    ("repositories", "Issue", "repo"),
    ("repositories", "PullRequest", "repo"),
    ("repositories", "Star", "repo"),
    ("repositories", "Fork", "repo"),
    ("repositories", "Watcher", "repo"),
]


def repository_fk_operations(*, db_constraint, use_slug=True):
    to_field = {"to_field": "slug"} if use_slug else {}
    return [
        migrations.AlterField(
            model_name="repositorysettings",
            name="repo",
            field=models.OneToOneField(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="settings",
                to="repositories.repository",
                **to_field,
            ),
        ),
        migrations.AlterField(
            model_name="issue",
            name="repo",
            field=models.ForeignKey(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="issues",
                to="repositories.repository",
                **to_field,
            ),
        ),
        migrations.AlterField(
            model_name="pullrequest",
            name="repo",
            field=models.ForeignKey(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="pull_requests",
                to="repositories.repository",
                **to_field,
            ),
        ),
        migrations.AlterField(
            model_name="star",
            name="repo",
            field=models.ForeignKey(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="stars",
                to="repositories.repository",
                **to_field,
            ),
        ),
        migrations.AlterField(
            model_name="fork",
            name="repo",
            field=models.ForeignKey(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="forks",
                to="repositories.repository",
                **to_field,
            ),
        ),
        migrations.AlterField(
            model_name="watcher",
            name="repo",
            field=models.ForeignKey(
                db_constraint=db_constraint,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="watchers",
                to="repositories.repository",
                **to_field,
            ),
        ),
    ]


def remap_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(apps, schema_editor, _REPOSITORY_RELATIONS)


def restore_repository_ids(apps, schema_editor):
    remap_repository_foreign_keys(
        apps,
        schema_editor,
        _REPOSITORY_RELATIONS,
        reverse=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("repositories", "0003_repository_slug"),
        ("users", "0002_repository_slug_fks"),
        ("collaborations", "0004_repository_slug_fks"),
        ("posts", "0003_repository_slug_fks"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=repository_fk_operations(db_constraint=False),
            state_operations=repository_fk_operations(db_constraint=False),
        ),
        migrations.RunPython(remap_repository_ids, restore_repository_ids),
        migrations.SeparateDatabaseAndState(
            database_operations=repository_fk_operations(db_constraint=True),
            state_operations=repository_fk_operations(db_constraint=True),
        ),
        migrations.RemoveField(
            model_name="repository",
            name="id",
        ),
        migrations.AlterField(
            model_name="repository",
            name="slug",
            field=models.SlugField(
                editable=False,
                max_length=271,
                primary_key=True,
                serialize=False,
            ),
        ),
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=repository_fk_operations(
                db_constraint=True,
                use_slug=False,
            ),
        ),
    ]
