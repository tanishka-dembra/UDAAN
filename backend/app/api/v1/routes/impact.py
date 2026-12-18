"""Routes for Livelihood Impact Records tracking monthly income outcomes."""

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.repositories.base import get_repositories, utc_now_iso
from app.schemas.common import ListResponse
from app.schemas.impact import ImpactRecordCreate, ImpactRecordResponse

router = APIRouter(prefix="/impact", tags=["Impact"])


@router.get(
    "",
    response_model=ListResponse[ImpactRecordResponse],
    summary="List livelihood impact records",
)
def list_impact_records(
    ngo_id: str | None = Query(default=None),
    beneficiary_id: str | None = Query(default=None),
    asset_id: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> ListResponse[ImpactRecordResponse]:
    repo = get_repositories(settings)["impact"]
    items = repo.list_items(
        {"ngo_id": ngo_id, "beneficiary_id": beneficiary_id, "asset_id": asset_id}
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get(
    "/{impact_id}",
    response_model=ImpactRecordResponse,
    summary="Get impact record by ID",
)
def get_impact_record(impact_id: str, settings: Settings = Depends(get_settings)) -> dict:
    return get_repositories(settings)["impact"].get_by_id(impact_id)


@router.post(
    "",
    response_model=ImpactRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record monthly livelihood impact for a deployed asset",
)
def create_impact_record(
    payload: ImpactRecordCreate, settings: Settings = Depends(get_settings)
) -> dict:
    repos = get_repositories(settings)
    repos["claims"].get_by_id(payload.claim_id)
    repos["assets"].get_by_id(payload.asset_id)
    repos["beneficiaries"].get_by_id(payload.beneficiary_id)

    record = {
        **payload.model_dump(),
        "recorded_at": utc_now_iso(),
    }
    return repos["impact"].create_item(record)

