"""Routes for Livelihood Impact Records tracking post-deployment outcomes."""

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.core.dependencies import (
    get_current_user,
    get_repos,
    get_storage_service,
    require_roles,
)
from app.repositories.base import TableRepository
from app.schemas.common import ListResponse
from app.schemas.impact import ImpactRecordCreate, ImpactRecordResponse
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/impact", tags=["Impact"])


@router.get(
    "",
    response_model=ListResponse[ImpactRecordResponse],
    summary="List role-scoped livelihood impact records",
)
def list_impact_records(
    ngo_id: str | None = Query(default=None),
    beneficiary_id: str | None = Query(default=None),
    asset_id: str | None = Query(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> ListResponse[ImpactRecordResponse]:
    items = DomainService(repos, storage).list_impact(
        current_user=current_user,
        ngo_id=ngo_id,
        beneficiary_id=beneficiary_id,
        asset_id=asset_id,
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.post(
    "",
    response_model=ImpactRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record monthly livelihood impact (NGO or Admin)",
)
def create_impact_record(
    payload: ImpactRecordCreate,
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).create_impact(payload, current_user)
