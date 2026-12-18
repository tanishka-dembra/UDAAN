"""Routes for Beneficiaries registered by partner NGOs (NGO & Admin access)."""

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.core.dependencies import get_repos, get_storage_service, require_roles
from app.repositories.base import TableRepository
from app.schemas.beneficiary import (
    BeneficiaryCreate,
    BeneficiaryResponse,
    DemographicGroup,
    ReadinessStatus,
)
from app.schemas.common import ListResponse
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/beneficiaries", tags=["Beneficiaries"])


@router.get(
    "",
    response_model=ListResponse[BeneficiaryResponse],
    summary="List registered beneficiaries (NGO sees own; Admin sees all)",
)
def list_beneficiaries(
    ngo_id: str | None = Query(default=None),
    demographic_group: DemographicGroup | None = Query(default=None),
    readiness_status: ReadinessStatus | None = Query(default=None),
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> ListResponse[BeneficiaryResponse]:
    items = DomainService(repos, storage).list_beneficiaries(
        current_user=current_user,
        ngo_id=ngo_id,
        demographic_group=demographic_group,
        readiness_status=readiness_status,
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get(
    "/{beneficiary_id}",
    response_model=BeneficiaryResponse,
    summary="Get beneficiary by ID",
)
def get_beneficiary(
    beneficiary_id: str,
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).get_beneficiary(beneficiary_id, current_user)


@router.post(
    "",
    response_model=BeneficiaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a beneficiary under an NGO",
)
def create_beneficiary(
    payload: BeneficiaryCreate,
    current_user: dict[str, Any] = Depends(require_roles("ngo", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).create_beneficiary(payload, current_user)
