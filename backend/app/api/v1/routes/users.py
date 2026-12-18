"""Routes for managing platform Users (Donor, NGO, Admin)."""

from fastapi import APIRouter, Depends, Query, status

from app.core.config import Settings, get_settings
from app.core.exceptions import ConflictError
from app.repositories.base import get_repositories, utc_now_iso
from app.schemas.common import ListResponse
from app.schemas.user import UserCreate, UserResponse, UserRole, UserStatus, UserStatusUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=ListResponse[UserResponse], summary="List users")
def list_users(
    role: UserRole | None = Query(default=None),
    user_status: UserStatus | None = Query(default=None, alias="status"),
    settings: Settings = Depends(get_settings),
) -> ListResponse[UserResponse]:
    repo = get_repositories(settings)["users"]
    items = repo.list_items({"role": role, "status": user_status})
    return ListResponse(items=items, total=len(items), data_source=settings.data_source)


@router.get("/{user_id}", response_model=UserResponse, summary="Get user by ID")
def get_user(user_id: str, settings: Settings = Depends(get_settings)) -> dict:
    return get_repositories(settings)["users"].get_by_id(user_id)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a Donor, NGO, or Admin profile",
)
def create_user(payload: UserCreate, settings: Settings = Depends(get_settings)) -> dict:
    repo = get_repositories(settings)["users"]
    existing = repo.list_items({"email": payload.email.lower()})
    if existing:
        raise ConflictError(f"A user with email '{payload.email}' already exists.")

    now = utc_now_iso()
    record = {
        **payload.model_dump(),
        "email": payload.email.lower(),
        # NGOs start as pending_verification in Stage 1 governance workflow
        "status": "pending_verification" if payload.role == "ngo" else "active",
        "created_at": now,
        "updated_at": now,
    }
    return repo.create_item(record)


@router.patch("/{user_id}/status", response_model=UserResponse, summary="Update user status")
def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    settings: Settings = Depends(get_settings),
) -> dict:
    repo = get_repositories(settings)["users"]
    return repo.update_fields(user_id, {"status": payload.status, "updated_at": utc_now_iso()})

