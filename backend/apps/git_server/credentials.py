from datetime import datetime

from django.http import HttpRequest
from django.utils import timezone

from apps.auth.models import AccessToken

from .tokens import hash_token, parse_basic_auth


def authenticate_request(request: HttpRequest) -> AccessToken | None:
    credentials: tuple[str, str] | None = parse_basic_auth(request.META.get("HTTP_AUTHORIZATION"))
    if credentials is None:
        return None
    username, token = credentials
    access: AccessToken | None = (
        AccessToken.objects.select_related("user")
        .filter(token_hash=hash_token(token), revoked_at__isnull=True)
        .first()
    )
    now: datetime = timezone.now()
    if access is None or not access.user.is_active:
        return None
    if access.user.get_username().lower() != username.lower():
        return None
    if access.expires_at is not None and access.expires_at <= now:
        return None
    AccessToken.objects.filter(pk=access.pk).update(last_used_at=now)
    return access