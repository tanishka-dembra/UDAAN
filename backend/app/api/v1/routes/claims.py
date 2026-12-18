"""Routes for NGO Asset Claims with role-scoped visibility and lifecycle sync."""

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
from app.schemas.claim import ClaimCreate, ClaimResponse, ClaimStatus, ClaimStatusUpdate
from app.schemas.common import ListResponse
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.get("", response_model=ListResponse[ClaimResponse], summary="List role-scoped asset claims")
def list_claims(
    ngo_id: str | None = Query(default=None),
    asset_id: str | None = Query(default=None),
    claim_status: ClaimStatus | None = Query(default=None, alias="status"),
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> ListResponse[ClaimResponse]:
    items = DomainService(repos, storage).list_claims(
        current_user=current_user,
        ngo_id=ngo_id,
        asset_id=asset_id,
        status_filter=claim_status,
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{claim_id}", response_model=ClaimResponse, summary="Get claim by ID")
def get_claim(
    claim_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).get_claim(claim_id, current_user)


@router.post(
    "",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an NGO claim for an available asset (Verified NGO or Admin)",
)
def create_claim(
    payload: ClaimCreate,
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).create_claim(payload, current_user)


@router.patch(
    "/{claim_id}/status",
    response_model=ClaimResponse,
    summary="Update claim status (Admin approves/rejects/ships; owning NGO marks delivered)",
)
def update_claim_status(
    claim_id: str,
    payload: ClaimStatusUpdate,
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).update_claim_status(
        claim_id, payload.status, current_user
    )
