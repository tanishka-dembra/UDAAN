"""Pydantic schemas for the Users DynamoDB entity (`udaan_users`)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

UserRole = Literal["donor", "ngo", "admin"]
UserStatus = Literal["active", "pending_verification", "suspended"]


class UserCreate(UdaanSchema):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    role: UserRole
    organization_name: str = Field(..., min_length=2, max_length=160)
    location: str = Field(..., min_length=2, max_length=120)


class UserStatusUpdate(UdaanSchema):
    status: UserStatus


class UserResponse(UdaanSchema):
    user_id: str
    full_name: str
    email: str
    role: UserRole
    organization_name: str
    location: str
    status: UserStatus
    created_at: str
    updated_at: str

