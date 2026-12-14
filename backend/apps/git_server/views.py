from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.http import Http404, HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from apps.auth.models import AccessToken 
from apps.repositories.models import Repository

from .credentials import authenticate_request
from .smart_http import build_environ, run_http_backend

SERVICES: frozenset[str] = frozenset({"git-upload-pack", "git-receive-pack"})
WRITE_SERVICE = "git-receive-pack"


def plain(status: int, message: str) -> HttpResponse:
    return HttpResponse(message, status=status, content_type="text/plain")


def challenge() -> HttpResponse:
    response = plain(401, "Authentication required")
    response["WWW-Authenticate"] = 'Basic realm="Metafrix", charset="UTF-8"'
    return response


def requested_service(request: HttpRequest, suffix: str) -> str | None:
    if suffix == "info/refs" and request.method == "GET":
        service = request.GET.get("service", "")
        return service if service in SERVICES else None
    
    if suffix in SERVICES and request.method == "POST":
        return suffix
    
    return None


def find_repository(owner: str, name: str) -> Repository | None:
    return (
        Repository.objects.select_related("owner")
        .filter(owner__username__iexact=owner, name=name)
        .first()
    )


def can_read(user: AbstractBaseUser | None, repository: Repository) -> bool:
    if repository.access == Repository.Access.PUBLIC:
        return True
    return user is not None and repository.owner_id == user.pk or repository.team.members.filter(user=user).exists()

def can_write(user: AbstractBaseUser, repository: Repository) -> bool:
    return repository.owner_id == user.pk  or repository.team.members.filter(user=user).exists()


def authorize(identity: AccessToken | None, repository: Repository | None, service: str) -> HttpResponse | None:
    user = identity.user if identity is not None else None
    if service == WRITE_SERVICE:
        if identity is None:
            return challenge() 
        
        if repository is None or not can_read(user, repository):
            return plain(404, "Not found")
        
        if not (identity.can_write and can_write(identity.user, repository)):
            return plain(403, "Write access denied")
        
        return None
    
    if repository is None or not can_read(user, repository):
        return challenge() if identity is None else plain(404, "Not found")
    
    return None


def repository_path(repository: Repository, project_root: Path) -> Path:
    candidate: Path = (project_root / repository.owner.username / f"{repository.name}.git").resolve()
    if not candidate.is_relative_to(project_root) or not candidate.is_dir():
        raise Http404
    
    return candidate


@csrf_exempt
def git_smart_http(request: HttpRequest, owner: str, repo: str, suffix: str) -> HttpResponse:
    service = requested_service(request, suffix)
    if service is None:
        return plain(403, "Only the Git Smart HTTP protocol is supported")
    
    identity = authenticate_request(request)
    if identity is None and request.META.get("HTTP_AUTHORIZATION"):
        return challenge()  
    
    repository = find_repository(owner, repo)
    denied = authorize(identity, repository, service)
    if denied is not None:
        return denied
    
    if repository is None:
        return plain(404, "Not found")
    
    project_root = Path(settings.GIT_REPOSITORY_ROOT).resolve()
    path_info = f"/{repository_path(repository, project_root).relative_to(project_root).as_posix()}/{suffix}"
    remote_user = identity.user.get_username() if identity is not None else None
    return run_http_backend(request, build_environ(request, project_root, path_info, remote_user))