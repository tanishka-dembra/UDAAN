"""Pydantic schemas for the Assets DynamoDB entity (`udaan_assets`)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

AssetCategory = Literal[
    "tailoring",
    "agriculture",
    "dairy",
    "food_processing",
    "digital_tools",
    "artisan_tools",
]
AssetCondition = Literal["new", "good", "refurbished"]
AssetStatus = Literal["available", "claimed", "deployed", "maintenance"]


class AssetCreate(UdaanSchema):
    donor_id: str = Field(..., min_length=3, max_length=64)
    title: str = Field(..., min_length=3, max_length=160)
    category: AssetCategory
    condition: AssetCondition
    quantity: int = Field(..., ge=1, le=500)
    estimated_value_inr: int = Field(..., ge=0)
    location: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=1000)
    # Reserved for Stage 2 Amazon S3 presigned image upload integration
    image_s3_key: str | None = None


class AssetStatusUpdate(UdaanSchema):
    status: AssetStatus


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
    description: str
    image_s3_key: str | None = None
    created_at: str
    updated_at: str

