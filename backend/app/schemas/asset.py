"""Pydantic schemas for the Assets DynamoDB entity (`udaan_assets`) and S3 media."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

AssetCategory = Literal[
    "winter_blankets",
    "warm_clothing",
    "winter_heating",
    "tailoring",
    "agriculture",
    "dairy",
    "food_processing",
    "digital_tools",
    "artisan_tools",
]
AssetCondition = Literal["new", "good", "refurbished"]
AssetStatus = Literal["available", "reserved", "claimed", "deployed", "maintenance"]


class AssetCreate(UdaanSchema):
    # Optional in payload: for Donor accounts, backend binds donor_id from the JWT
    donor_id: str | None = Field(default=None, min_length=3, max_length=64)
    title: str = Field(..., min_length=3, max_length=160)
    category: AssetCategory
    condition: AssetCondition
    quantity: int = Field(..., ge=1, le=500)
    estimated_value_inr: int = Field(..., ge=0)
    location: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=1000)
    image_s3_key: str | None = None


class AssetStatusUpdate(UdaanSchema):
    status: AssetStatus


class PresignedUploadRequest(UdaanSchema):
    filename: str = Field(..., min_length=3, max_length=180)
    content_type: str = Field(..., min_length=5, max_length=64)
    file_size_bytes: int = Field(..., ge=1)


class PresignedUploadResponse(UdaanSchema):
    upload_url: str
    object_key: str
    method: str = "PUT"
    expires_in: int
    storage_mode: Literal["s3", "mock"]


class ConfirmImageRequest(UdaanSchema):
    object_key: str = Field(..., min_length=5, max_length=300)


class AssetResponse(UdaanSchema):
    asset_id: str
    donor_id: str
    title: str
    category: AssetCategory
    condition: AssetCondition
    quantity: int
    estimated_value_inr: int
    location: str
    status: AssetStatus
    active_claim_id: str | None = None
    description: str
    image_s3_key: str | None = None
    # Computed dynamically via S3 presigned GET URL (never stored in DynamoDB)
    image_url: str | None = None
    created_at: str
    updated_at: str
