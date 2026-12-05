from django.utils.text import slugify


def populate_repository_slugs(apps, schema_editor):
    Repository = apps.get_model("repositories", "Repository")

    for repository in Repository.objects.select_related("owner").order_by("id").iterator():
        base_slug = slugify(f"{repository.owner.username}-{repository.name}") or "repository"
        candidate = base_slug[:271]
        suffix = 2
        while Repository.objects.filter(slug=candidate).exists():
            suffix_text = f"-{suffix}"
            candidate = f"{base_slug[:271 - len(suffix_text)]}{suffix_text}"
            suffix += 1
        Repository.objects.filter(pk=repository.pk).update(slug=candidate)


def remap_repository_foreign_keys(apps, schema_editor, relations, *, reverse=False):
    Repository = apps.get_model("repositories", "Repository")
    connection = schema_editor.connection
    quote_name = connection.ops.quote_name

    repository_table = quote_name(Repository._meta.db_table)
    source_column = quote_name("slug" if reverse else "id")
    target_column = quote_name("id" if reverse else "slug")

    with connection.cursor() as cursor:
        for app_label, model_name, field_name in relations:
            model = apps.get_model(app_label, model_name)
            related_table = quote_name(model._meta.db_table)
            related_column = quote_name(model._meta.get_field(field_name).column)
            source = f"CAST({repository_table}.{source_column} AS TEXT)"
            related = f"CAST({related_table}.{related_column} AS TEXT)"
            cursor.execute(
                f"UPDATE {related_table} SET {related_column} = ("
                f"SELECT {repository_table}.{target_column} FROM {repository_table} "
                f"WHERE {source} = {related}) "
                f"WHERE {related_column} IS NOT NULL AND EXISTS ("
                f"SELECT 1 FROM {repository_table} WHERE {source} = {related})"
            )
