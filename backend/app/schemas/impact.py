"""Pydantic schemas for the Impact Records DynamoDB entity (`udaan_impact_records`)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

SustainabilityStatus = Literal["on_track", "needs_support", "graduated"]


class ImpactRecordCreate(UdaanSchema):
    claim_id: str = Field(..., min_length=3, max_length=64)
    # Optional: derived from the linked claim/beneficiary on the backend if omitted
    asset_id: str | None = Field(default=None, min_length=3, max_length=64)
    beneficiary_id: str | None = Field(default=None, min_length=3, max_length=64)
    ngo_id: str | None = Field(default=None, min_length=3, max_length=64)
    reporting_month: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    monthly_income_inr: int = Field(..., ge=0)
    baseline_income_inr: int | None = Field(default=None, ge=0)
    jobs_supported: int = Field(default=1, ge=1, le=500)
    sustainability_status: SustainabilityStatus = "on_track"
    milestone_note: str = Field(..., min_length=3, max_length=500)


class ImpactRecordResponse(UdaanSchema):
    impact_id: str
    claim_id: str
    asset_id: str
    beneficiary_id: str
    ngo_id: str
    reporting_month: str
    monthly_income_inr: int
    baseline_income_inr: int
    jobs_supported: int
    sustainability_status: SustainabilityStatus
    milestone_note: str
    recorded_at: str
