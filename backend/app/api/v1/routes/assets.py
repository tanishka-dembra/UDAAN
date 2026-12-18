"""Routes for Productive Assets donated to the UDAAN Asset Bank."""

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.repositories.base import get_repositories, utc_now_iso
from app.schemas.asset import (
    AssetCategory,
    AssetCreate,
    AssetResponse,
    AssetStatus,
    AssetStatusUpdate,
)
from app.schemas.common import ListResponse

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("", response_model=ListResponse[AssetResponse], summary="List productive assets")
def list_assets(
    category: AssetCategory | None = Query(default=None),
    asset_status: AssetStatus | None = Query(default=None, alias="status"),
    donor_id: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> ListResponse[AssetResponse]:
    repo = get_repositories(settings)["assets"]
    items = repo.list_items(
        {"category": category, "status": asset_status, "donor_id": donor_id}
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{asset_id}", response_model=AssetResponse, summary="Get asset by ID")
def get_asset(asset_id: str, settings: Settings = Depends(get_settings)) -> dict:
    return get_repositories(settings)["assets"].get_by_id(asset_id)


@router.post(
    "",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="List a new unused productive asset",
)
def create_asset(payload: AssetCreate, settings: Settings = Depends(get_settings)) -> dict:
    repos = get_repositories(settings)
    # Verify donor exists before attaching an asset to them
    repos["users"].get_by_id(payload.donor_id)

    now = utc_now_iso()
    record = {
        **payload.model_dump(),
        "status": "available",
        "created_at": now,
        "updated_at": now,
    }
    return repos["assets"].create_item(record)


@router.patch("/{asset_id}/status", response_model=AssetResponse, summary="Update asset status")
def update_asset_status(
    asset_id: str,
    payload: AssetStatusUpdate,
    settings: Settings = Depends(get_settings),
) -> dict:
    repo = get_repositories(settings)["assets"]
    return repo.update_fields(asset_id, {"status": payload.status, "updated_at": utc_now_iso()})

