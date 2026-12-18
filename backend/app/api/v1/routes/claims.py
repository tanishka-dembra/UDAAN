"""Routes for NGO Asset Claims linking assets to beneficiaries."""

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.core.exceptions import ConflictError
from app.repositories.base import get_repositories, utc_now_iso
from app.schemas.claim import ClaimCreate, ClaimResponse, ClaimStatus, ClaimStatusUpdate
from app.schemas.common import ListResponse

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.get("", response_model=ListResponse[ClaimResponse], summary="List asset claims")
def list_claims(
    ngo_id: str | None = Query(default=None),
    asset_id: str | None = Query(default=None),
    claim_status: ClaimStatus | None = Query(default=None, alias="status"),
    settings: Settings = Depends(get_settings),
) -> ListResponse[ClaimResponse]:
    repo = get_repositories(settings)["claims"]
    items = repo.list_items(
        {"ngo_id": ngo_id, "asset_id": asset_id, "status": claim_status}
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{claim_id}", response_model=ClaimResponse, summary="Get claim by ID")
def get_claim(claim_id: str, settings: Settings = Depends(get_settings)) -> dict:
    return get_repositories(settings)["claims"].get_by_id(claim_id)


@router.post(
    "",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an NGO claim for an available asset",
)
def create_claim(payload: ClaimCreate, settings: Settings = Depends(get_settings)) -> dict:
    repos = get_repositories(settings)
    asset = repos["assets"].get_by_id(payload.asset_id)
    repos["users"].get_by_id(payload.ngo_id)
    repos["beneficiaries"].get_by_id(payload.beneficiary_id)

    if asset.get("status") != "available":
        raise ConflictError(
            f"Asset '{payload.asset_id}' is currently '{asset.get('status')}' and cannot be claimed."
        )

    now = utc_now_iso()
    record = {
        **payload.model_dump(),
        "status": "pending_review",
        "requested_at": now,
        "updated_at": now,
    }
    return repos["claims"].create_item(record)


@router.patch("/{claim_id}/status", response_model=ClaimResponse, summary="Update claim status")
def update_claim_status(
    claim_id: str,
    payload: ClaimStatusUpdate,
    settings: Settings = Depends(get_settings),
) -> dict:
    repo = get_repositories(settings)["claims"]
    return repo.update_fields(claim_id, {"status": payload.status, "updated_at": utc_now_iso()})

