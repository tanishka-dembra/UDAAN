"""Routes for Productive Assets and secure Amazon S3 image uploads."""

from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.core.config import Settings, get_settings
from app.core.dependencies import (
    get_current_user,
    get_repos,
    get_storage_service,
    require_roles,
)
from app.core.exceptions import AppError, NotFoundError
from app.db.mock_store import mock_store
from app.repositories.base import TableRepository
from app.schemas.asset import (
    AssetCategory,
    AssetCreate,
    AssetResponse,
    AssetStatus,
    AssetStatusUpdate,
    ConfirmImageRequest,
    PresignedUploadRequest,
    PresignedUploadResponse,
)
from app.schemas.common import ListResponse
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("", response_model=ListResponse[AssetResponse], summary="List productive assets")
def list_assets(
    category: AssetCategory | None = Query(default=None),
    asset_status: AssetStatus | None = Query(default=None, alias="status"),
    donor_id: str | None = Query(default=None),
    mine: bool = Query(default=False, description="When true, return only current user's assets"),
    current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
    settings: Settings = Depends(get_settings),
) -> ListResponse[AssetResponse]:
    items = DomainService(repos, storage).list_assets(
        current_user=current_user,
        category=category,
        status_filter=asset_status,
        donor_id=donor_id,
        mine=mine,
    )
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{asset_id}", response_model=AssetResponse, summary="Get asset by ID")
def get_asset(
    asset_id: str,
    _current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).get_asset(asset_id)


@router.post(
    "",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="List a new unused productive asset (Donor or Admin)",
)
def create_asset(
    payload: AssetCreate,
    current_user: dict[str, Any] = Depends(require_roles("donor", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).create_asset(payload, current_user)


@router.patch(
    "/{asset_id}/status",
    response_model=AssetResponse,
    summary="Update asset lifecycle status (Owning Donor or Admin)",
)
def update_asset_status(
    asset_id: str,
    payload: AssetStatusUpdate,
    current_user: dict[str, Any] = Depends(require_roles("donor", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).update_asset_status(
        asset_id, payload.status, current_user
    )


@router.post(
    "/{asset_id}/image/presign",
    response_model=PresignedUploadResponse,
    summary="Request a pre-signed URL to upload an asset image (Owning Donor or Admin)",
)
def presign_asset_image_upload(
    asset_id: str,
    payload: PresignedUploadRequest,
    request: Request,
    current_user: dict[str, Any] = Depends(require_roles("donor", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    DomainService(repos, storage).assert_can_manage_asset(asset_id, current_user)
    base_url = str(request.base_url).rstrip("/")
    return storage.create_presigned_upload(
        asset_id=asset_id,
        filename=payload.filename,
        content_type=payload.content_type,
        file_size_bytes=payload.file_size_bytes,
        base_api_url=base_url,
    )


@router.put(
    "/{asset_id}/image/mock-upload",
    summary="Local mock S3 upload receiver used only when S3 is in mock mode",
)
async def receive_mock_image_upload(
    asset_id: str,
    request: Request,
    object_key: str = Query(..., min_length=5),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, str]:
    if storage.use_s3:
        raise AppError("Mock upload endpoint is disabled in AWS S3 mode.", status_code=400)
    if not object_key.startswith(f"assets/{asset_id}/"):
        raise AppError("Invalid object key prefix for asset.", status_code=400)

    body = await request.body()
    mime = storage.validate_image_bytes(body, object_key)
    mock_store.put_media(object_key, body, mime)
    return {"status": "uploaded", "object_key": object_key}


@router.post(
    "/{asset_id}/image/confirm",
    response_model=AssetResponse,
    summary="Confirm uploaded asset image and save `image_s3_key` in DynamoDB",
)
def confirm_asset_image_upload(
    asset_id: str,
    payload: ConfirmImageRequest,
    current_user: dict[str, Any] = Depends(require_roles("donor", "admin")),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, Any]:
    return DomainService(repos, storage).attach_asset_image(
        asset_id, payload.object_key, current_user
    )


@router.get(
    "/{asset_id}/image",
    summary="Get an authorized view URL for an asset's image",
)
def get_asset_image_url(
    asset_id: str,
    _current_user: dict[str, Any] = Depends(get_current_user),
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> dict[str, str | None]:
    asset = repos["assets"].get_by_id(asset_id)
    key = asset.get("image_s3_key")
    view_url = storage.get_view_url(asset_id, key)
    if not key or not view_url:
        raise NotFoundError("Asset image", asset_id)
    return {"asset_id": asset_id, "image_s3_key": key, "image_url": view_url}


@router.get(
    "/{asset_id}/image/file",
    summary="Stream uploaded mock asset image bytes when running in mock mode",
)
def stream_mock_asset_image(
    asset_id: str,
    repos: dict[str, TableRepository] = Depends(get_repos),
    storage: StorageService = Depends(get_storage_service),
) -> Response:
    if storage.use_s3:
        raise NotFoundError("Mock asset image", asset_id)
    asset = repos["assets"].get_by_id(asset_id)
    key = asset.get("image_s3_key")
    media = mock_store.get_media(key) if key else None
    if not media:
        raise NotFoundError("Asset image", asset_id)
    return Response(content=media["content"], media_type=media["content_type"])
