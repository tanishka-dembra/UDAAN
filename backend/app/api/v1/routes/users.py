"""Routes for managing platform Users (Admin governance + self profile)."""

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.core.dependencies import (
    get_current_user,
    get_repos,
    get_storage_service,
    require_roles,
)
from app.repositories.base import TableRepository
from app.schemas.common import ListResponse
from app.schemas.user import UserResponse, UserRole, UserStatus, UserStatusUpdate
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=ListResponse[UserResponse], summary="List all platform users (Admin only)")
def list_users(
    role: UserRole | None = Query(default=None),
    user_status: UserStatus | None = Query(default=None, alias="status"),
    _admin: dict[str, Any] = Depends(require_roles("admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> ListResponse[UserResponse]:
    items = DomainService(repos, storage).list_users(role=role, status_filter=user_status)
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{user_id}", response_model=UserResponse, summary="Get user profile by ID")
def get_user(
    user_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).get_user(user_id, current_user)


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="Verify, activate, or suspend a user/NGO account (Admin only)",
)
def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    admin_user: dict[str, Any] = Depends(require_roles("admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).update_user_status(
        user_id, payload.status, admin_user
    )
