from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any

import pygit2

from django.conf import settings

from apps.repositories.models import Repository


MAX_BLOB_BYTES = 1_000_000
MAX_TREE_ENTRIES = 5_000


class GitStorageUnavailable(RuntimeError):
    pass


class GitObjectNotFound(LookupError):
    pass


class InvalidGitPath(ValueError):
    pass


class GitBlobTooLarge(ValueError):
    pass


class GitTreeTooLarge(ValueError):
    pass


class GitBinaryFile(ValueError):
    pass


def rename_master_to_main(repo: pygit2.Repository) -> None:
    if "master" in repo.branches:
        master_ref = repo.lookup_reference("refs/heads/master")
        master_ref.rename("refs/heads/main", force=True)
        repo.set_head("refs/heads/main")


def open_repository_for_model(repository: Repository) -> pygit2.Repository:
    try:
        return pygit2.Repository(str(_repository_path(repository)))
    except (OSError, pygit2.GitError, ValueError) as error:
        raise GitStorageUnavailable("Le stockage Git du dépôt est illisible.") from error


def init_repo(
    repo_path: str,
    author_name: str,
    author_email: str,
    readme_text: str | None = None,
    license_text: str | None = None,
    gitignore: str | None = None,
) -> pygit2.Repository:
    repo = pygit2.init_repository(repo_path, bare=True)
    rename_master_to_main(repo)

    builder = repo.TreeBuilder()
    files_count = 0

    if readme_text:
        readme_blob = repo.create_blob(readme_text.encode("utf-8"))
        builder.insert("README.md", readme_blob, pygit2.GIT_FILEMODE_BLOB)
        files_count += 1
    if license_text:
        license_blob = repo.create_blob(license_text.encode("utf-8"))
        builder.insert("LICENSE", license_blob, pygit2.GIT_FILEMODE_BLOB)
        files_count += 1
    if gitignore:
        gitignore_blob = repo.create_blob(gitignore.encode("utf-8"))
        builder.insert(".gitignore", gitignore_blob, pygit2.GIT_FILEMODE_BLOB)
        files_count += 1

    if not files_count:
        repo.set_head("refs/heads/main")
        return repo

    tree_oid = builder.write()
    author = pygit2.Signature(author_name, author_email)
    committer = pygit2.Signature(author_name, author_email)
    repo.create_commit(
        "refs/heads/main",
        author,
        committer,
        "Commit initial",
        tree_oid,
        [],
    )
    return repo


def get_repo_metadata(repo: pygit2.Repository, commit: pygit2.Commit | None = None, limit: int | None = None) -> dict:
    local_branches = list(repo.branches.local)
    commits: list[dict] = []

    try:
        target = commit.id if commit is not None else repo.head.target
        for item in repo.walk(target, pygit2.GIT_SORT_TIME):
            commits.append({
                "sha": str(item.id),
                "message": (item.message or "").strip(),
                "author": f"{item.author.name} <{item.author.email}>",
                "author_name": item.author.name,
                "author_email": item.author.email,
                "time": item.commit_time,
            })
            if limit is not None and len(commits) >= limit:
                break
    except pygit2.GitError:
        pass

    tags = [
        ref.replace("refs/tags/", "")
        for ref in repo.references
        if ref.startswith("refs/tags/")
    ]

    return {"branches": local_branches, "commits": commits, "tags": tags}


def get_pull_request_diff(repo: pygit2.Repository, target_branch: str, source_branch: str) -> dict[str, Any]:
    target_ref = repo.lookup_reference(f"refs/heads/{target_branch}").peel()
    source_ref = repo.lookup_reference(f"refs/heads/{source_branch}").peel()
    diff = repo.diff(target_ref, source_ref)

    summary = {
        "files_changed": diff.stats.files_changed,
        "insertions": diff.stats.insertions,
        "deletions": diff.stats.deletions,
        "files_details": []
    }

    status_map = {
        pygit2.GIT_DELTA_ADDED: "ADDED",
        pygit2.GIT_DELTA_MODIFIED: "MODIFIED",
        pygit2.GIT_DELTA_DELETED: "DELETED",
        pygit2.GIT_DELTA_RENAMED: "RENAMED",
    }
    for delta in diff.deltas:
        file_status = status_map.get(delta.status, "UNKNOWN")
        file_path = delta.new_file.path if file_status != "DELETED" else delta.old_file.path
        summary["files_details"].append({
            "path": file_path,
            "status": file_status,
            "old_path": delta.old_file.path if file_status == "RENAMED" else None,
        })

    summary["patches"] = []
    for patch in diff:
        patch_hunks: dict[str, list[str]] = {}
        for hunk in patch.hunks:
            patch_hunks[f"{hunk.old_start}:{hunk.new_start}"] = [
                f"  {line.origin} {line.content.strip()}"
                for line in hunk.lines
            ]
        summary["patches"].append(patch_hunks)

    return summary


def validate_tree_path(path: str) -> list[str]:
    if path in ("", ".", "root"):
        return []
    if len(path) > 500 or path.startswith("/") or "\\" in path or "\0" in path:
        raise InvalidGitPath("Chemin Git invalide.")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise InvalidGitPath("Chemin Git invalide.")
    return parts


def _repository_path(repository: Repository) -> Path:
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", repository.name)
        or ".." in repository.name
    ):
        raise GitStorageUnavailable("Le chemin du dépôt est invalide.")
    configured_root = Path(settings.GIT_REPOSITORY_ROOT).expanduser().absolute()
    try:
        root = configured_root.resolve(strict=True)
    except OSError as error:
        raise GitStorageUnavailable("Le stockage Git est indisponible.") from error

    owner_path = configured_root / str(repository.owner_id)
    repo_path = owner_path / repository.name
    if owner_path.is_symlink() or repo_path.is_symlink():
        raise GitStorageUnavailable("Le chemin du dépôt est invalide.")
    try:
        repo_path = repo_path.resolve(strict=True)
        owner_root = owner_path.resolve(strict=True)
    except OSError as error:
        raise GitStorageUnavailable("Le stockage Git est indisponible.") from error
    if not repo_path.is_relative_to(root) or repo_path.parent != owner_root:
        raise GitStorageUnavailable("Le chemin du dépôt est invalide.")
    if not repo_path.is_dir():
        raise GitStorageUnavailable("Le stockage Git du dépôt est indisponible.")
    return repo_path


def _open_repository(repository: Repository) -> tuple[pygit2.Repository, Any]:
    return open_repository_for_model(repository), pygit2


def _get_commit(
    git_repository: pygit2.Repository,
    repository: Repository,
    branch: str | None,
) -> pygit2.Commit | None:
    branch_name = branch or repository.default_branch
    if not branch_name or len(branch_name) > 255:
        raise GitObjectNotFound("Branche introuvable.")

    reference_name = f"refs/heads/{branch_name}"
    try:
        if not pygit2.reference_is_valid_name(reference_name):
            raise GitObjectNotFound("Branche introuvable.")
    except (TypeError, ValueError) as error:
        raise GitObjectNotFound("Branche introuvable.") from error

    try:
        commit, _ = git_repository.resolve_refish(reference_name)
    except (KeyError, ValueError, pygit2.GitError) as error:
        if not list(git_repository.branches.local) and branch_name == repository.default_branch:
            return None
        raise GitObjectNotFound("Branche introuvable.") from error
    if not isinstance(commit, pygit2.Commit):
        raise GitObjectNotFound("Branche introuvable.")
    return commit


def list_repository_branches(repository: Repository) -> list[str]:
    git_repository, _ = _open_repository(repository)
    return sorted(get_repo_metadata(git_repository)["branches"])


def read_repository_tree(
    repository: Repository,
    path: str = "",
    branch: str | None = None,
) -> list[dict[str, Any]]:
    path_parts = validate_tree_path(path)
    git_repository, _ = _open_repository(repository)
    commit = _get_commit(git_repository, repository, branch)
    if commit is None:
        return []

    tree = commit.tree
    for part in path_parts:
        entry = next((candidate for candidate in tree if candidate.name == part), None)
        if entry is None:
            raise GitObjectNotFound("Chemin Git introuvable.")
        obj = git_repository[entry.id]
        if not isinstance(obj, pygit2.Tree):
            raise GitObjectNotFound("Le chemin ne désigne pas un dossier.")
        tree = obj

    if len(tree) > MAX_TREE_ENTRIES:
        raise GitTreeTooLarge("Ce dossier contient trop d’éléments pour être affiché.")

    items = []
    for entry in tree:
        obj = git_repository[entry.id]
        is_directory = isinstance(obj, pygit2.Tree)
        items.append({
            "name": entry.name,
            "path": "/".join([*path_parts, entry.name]),
            "type": "dir" if is_directory else "file",
            "size": None if is_directory else getattr(obj, "size", None),
        })
    return sorted(items, key=lambda item: (item["type"] != "dir", item["name"].casefold()))


def read_repository_blob(
    repository: Repository,
    path: str,
    branch: str | None = None,
) -> dict[str, Any]:
    path_parts = validate_tree_path(path)
    if not path_parts:
        raise InvalidGitPath("Un chemin de fichier est requis.")

    git_repository, _ = _open_repository(repository)
    commit = _get_commit(git_repository, repository, branch)
    if commit is None:
        raise GitObjectNotFound("Fichier Git introuvable.")

    tree = commit.tree
    for part in path_parts[:-1]:
        entry = next((candidate for candidate in tree if candidate.name == part), None)
        if entry is None:
            raise GitObjectNotFound("Fichier Git introuvable.")
        obj = git_repository[entry.id]
        if not isinstance(obj, pygit2.Tree):
            raise GitObjectNotFound("Fichier Git introuvable.")
        tree = obj

    entry = next((candidate for candidate in tree if candidate.name == path_parts[-1]), None)
    if entry is None:
        raise GitObjectNotFound("Fichier Git introuvable.")
    blob = git_repository[entry.id]
    if not isinstance(blob, pygit2.Blob):
        raise GitObjectNotFound("Fichier Git introuvable.")
    if blob.size > MAX_BLOB_BYTES:
        raise GitBlobTooLarge("Ce fichier dépasse la limite de lecture en ligne.")

    content = blob.data
    if b"\0" in content[:8192]:
        raise GitBinaryFile("Les fichiers binaires ne peuvent pas être affichés en ligne.")
    try:
        decoded_content = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise GitBinaryFile("Ce fichier n’est pas un texte UTF-8 affichable.") from error
    return {"path": "/".join(path_parts), "size": blob.size, "content": decoded_content}


def list_repository_commits(
    repository: Repository,
    branch: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    git_repository, _ = _open_repository(repository)
    commit = _get_commit(git_repository, repository, branch)
    if commit is None:
        return []

    metadata = get_repo_metadata(
        git_repository,
        commit=commit,
        limit=max(1, min(limit, 100)),
    )
    return [
        {
            "id": item["sha"],
            "message": item["message"][:2000],
            "authorName": item["author_name"] or "Contributeur",
            "authorEmail": item["author_email"] or "",
            "date": datetime.fromtimestamp(item["time"], tz=timezone.utc).isoformat(),
        }
        for item in metadata["commits"]
    ]