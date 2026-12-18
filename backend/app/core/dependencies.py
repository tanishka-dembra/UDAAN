"""FastAPI dependency injection helpers for repositories, auth, and RBAC."""

from typing import Any, Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.repositories.base import TableRepository, get_repositories
from app.services.auth_service import AuthService, sanitize_user
from app.services.storage_service import StorageService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_repos(settings: Settings = Depends(get_settings)) -> dict[str, TableRepository]:
    """Provide the configured repository dictionary via dependency injection."""
    return get_repositories(settings)


def get_storage_service(settings: Settings = Depends(get_settings)) -> StorageService:
    """Provide the S3/mock StorageService via dependency injection."""
    return StorageService(settings)


def get_auth_service(
    repos: dict[str, TableRepository] = Depends(get_repos),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    """Provide the AuthService via dependency injection."""
    return AuthService(repos["users"], settings)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    repos: dict[str, TableRepository] = Depends(get_repos),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Validate Bearer JWT token and return the live sanitized user record."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing or invalid Authorization Bearer token.")

    payload = decode_access_token(credentials.credentials, settings)
    user_id = payload["sub"]

    try:
        user = repos["users"].get_by_id(user_id)
    except NotFoundError as exc:
        raise UnauthorizedError("Authenticated user no longer exists.") from exc

    if user.get("status") == "suspended":
        raise ForbiddenError("This account has been suspended.")

    return sanitize_user(user)


def require_roles(*allowed_roles: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Dependency factory enforcing Role-Based Access Control (RBAC) on endpoints."""

    def _role_guard(
        current_user: dict[str, Any] = Depends(get_current_user),
    ) -> dict[str, Any]:
        if current_user.get("role") not in allowed_roles:
            raise ForbiddenError(
                f"Role '{current_user.get('role')}' is not authorized for this action."
            )
        return current_user

    return _role_guard

