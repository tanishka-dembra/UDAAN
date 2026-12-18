"""Authentication service: registration, login, and user profile sanitization."""

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.base import TableRepository, utc_now_iso
from app.schemas.auth import LoginRequest, RegisterRequest


def sanitize_user(user: dict[str, Any]) -> dict[str, Any]:
    """Strip sensitive fields such as `password_hash` before returning a user."""
    return {k: v for k, v in user.items() if k != "password_hash"}


class AuthService:
    """Encapsulates user registration, credential verification, and JWT issuance."""

    def __init__(self, users_repo: TableRepository, settings: Settings) -> None:
        self.users_repo = users_repo
        self.settings = settings

    def find_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Look up a user via the `email-index` DynamoDB GSI (or mock store)."""
        matches = self.users_repo.query_by_index(
            index_name="email-index",
            key_name="email",
            key_value=email.strip().lower(),
        )
        return matches[0] if matches else None

    def register(self, payload: RegisterRequest) -> dict[str, Any]:
        """Register a new Donor or NGO user and return a signed JWT bundle."""
        normalized_email = payload.email.strip().lower()
        if self.find_user_by_email(normalized_email):
            raise ConflictError(f"An account with email '{normalized_email}' already exists.")

        now = utc_now_iso()
        # NGOs require Admin verification before submitting asset claims
        initial_status = "pending_verification" if payload.role == "ngo" else "active"

        record = {
            "full_name": payload.full_name,
            "email": normalized_email,
            "password_hash": hash_password(payload.password),
            "role": payload.role,
            "organization_name": payload.organization_name,
            "location": payload.location,
            "status": initial_status,
            "created_at": now,
            "updated_at": now,
        }
        created = self.users_repo.create_item(record)
        token, expires_in = create_access_token(
            subject=created["user_id"],
            role=created["role"],
            settings=self.settings,
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": sanitize_user(created),
        }

    def login(self, payload: LoginRequest) -> dict[str, Any]:
        """Verify email and password, reject suspended users, and issue a JWT."""
        user = self.find_user_by_email(payload.email)
        if not user or not verify_password(payload.password, user.get("password_hash", "")):
            raise UnauthorizedError("Invalid email or password.")

        if user.get("status") == "suspended":
            raise ForbiddenError("Your account has been suspended. Contact a platform admin.")

        token, expires_in = create_access_token(
            subject=user["user_id"],
            role=user["role"],
            settings=self.settings,
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": sanitize_user(user),
        }

