"""Role-scoped dashboard summary endpoint (derived strictly from JWT)."""

from typing import Any

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.dependencies import get_current_user, get_repos, get_storage_service
from app.repositories.base import TableRepository
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", summary="Get authenticated user's role-scoped summary metrics")
def get_dashboard_summary(
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    service = DomainService(repos, storage)
    return service.get_dashboard_summary(current_user, settings.data_source)
