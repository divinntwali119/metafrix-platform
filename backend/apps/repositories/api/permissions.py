from rest_framework.permissions import BasePermission, SAFE_METHODS

from ..models import Repository


class RepositoryVisibilityPermission(BasePermission):
    def has_object_permission(self, request, view, repository: Repository) -> bool:
        return (
            repository.access == Repository.Access.PUBLIC
            or (
                request.user.is_authenticated
                and repository.owner_id == request.user.pk
            )
        )


class RepositoryReadPermission(RepositoryVisibilityPermission):
    def has_permission(self, request, view) -> bool:
        return request.method in SAFE_METHODS


class RepositoryListPermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        return request.method in SAFE_METHODS or bool(
            request.user and request.user.is_authenticated
        )


class RepositoryMetadataPermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, repository: Repository) -> bool:
        return repository.owner_id == request.user.pk


class RepositoryInteractionPermission(RepositoryVisibilityPermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)


class IssuePermission(RepositoryVisibilityPermission):
    def has_permission(self, request, view) -> bool:
        return request.method in SAFE_METHODS or bool(
            request.user and request.user.is_authenticated
        )


class PullRequestPermission(RepositoryVisibilityPermission):
    def has_permission(self, request, view) -> bool:
        return request.method in SAFE_METHODS or bool(
            request.user and request.user.is_authenticated
        )
