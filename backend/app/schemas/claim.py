"""Pydantic schemas for the Claims DynamoDB entity (`udaan_claims`)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

ClaimStatus = Literal[
    "pending_review",
    "approved",
    "in_transit",
    "delivered",
    "rejected",
]


class ClaimCreate(UdaanSchema):
    asset_id: str = Field(..., min_length=3, max_length=64)
    # Optional for NGOs: backend derives ngo_id from the authenticated JWT user
    ngo_id: str | None = Field(default=None, min_length=3, max_length=64)
    beneficiary_id: str = Field(..., min_length=3, max_length=64)
    purpose_summary: str = Field(..., min_length=5, max_length=600)


class ClaimStatusUpdate(UdaanSchema):
    status: ClaimStatus


class ClaimResponse(UdaanSchema):
    claim_id: str
    asset_id: str
    ngo_id: str
    beneficiary_id: str
    status: ClaimStatus
    purpose_summary: str
    requested_at: str
    updated_at: str
