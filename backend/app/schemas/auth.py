"""Pydantic schemas for Authentication (registration, login, JWT tokens)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema
from app.schemas.user import UserResponse

PublicRegisterRole = Literal["donor", "ngo"]


class RegisterRequest(UdaanSchema):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=8, max_length=128)
    role: PublicRegisterRole
    organization_name: str = Field(..., min_length=2, max_length=160)
    location: str = Field(..., min_length=2, max_length=120)


class LoginRequest(UdaanSchema):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(UdaanSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

