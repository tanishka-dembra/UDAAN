"""Routes for Beneficiaries registered by partner NGOs."""

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.repositories.base import get_repositories, utc_now_iso
from app.schemas.beneficiary import (
    BeneficiaryCreate,
    BeneficiaryResponse,
    DemographicGroup,
    ReadinessStatus,
)
from app.schemas.common import ListResponse

router = APIRouter(prefix="/beneficiaries", tags=["Beneficiaries"])


@router.get(
    "",
    response_model=ListResponse[BeneficiaryResponse],
    summary="List registered beneficiaries",
)
def list_beneficiaries(
    ngo_id: str | None = Query(default=None),
    demographic_group: DemographicGroup | None = Query(default=None),
    readiness_status: ReadinessStatus | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> ListResponse[BeneficiaryResponse]:
    repo = get_repositories(settings)["beneficiaries"]
    items = repo.list_items(
        {
            "ngo_id": ngo_id,
            "demographic_group": demographic_group,
            "readiness_status": readiness_status,
        }
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get(
    "/{beneficiary_id}",
    response_model=BeneficiaryResponse,
    summary="Get beneficiary by ID",
)
def get_beneficiary(
    beneficiary_id: str, settings: Settings = Depends(get_settings)
) -> dict:
    return get_repositories(settings)["beneficiaries"].get_by_id(beneficiary_id)


@router.post(
    "",
    response_model=BeneficiaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a beneficiary under an NGO",
)
def create_beneficiary(
    payload: BeneficiaryCreate, settings: Settings = Depends(get_settings)
) -> dict:
    repos = get_repositories(settings)
    repos["users"].get_by_id(payload.ngo_id)

    now = utc_now_iso()
    record = {
        **payload.model_dump(),
        "created_at": now,
        "updated_at": now,
    }
    return repos["beneficiaries"].create_item(record)

