"""Pydantic schemas for the Beneficiaries DynamoDB entity (`udaan_beneficiaries`)."""

from typing import Literal

from pydantic import Field

from app.schemas.common import UdaanSchema

DemographicGroup = Literal[
    "winter_shelter",
    "woman_entrepreneur",
    "youth",
    "skilled_artisan",
    "self_help_group",
]
ReadinessStatus = Literal["verified", "training", "matched", "active"]


class BeneficiaryCreate(UdaanSchema):
    # Optional for NGOs: backend binds ngo_id from the authenticated NGO user
    ngo_id: str | None = Field(default=None, min_length=3, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=140)
    demographic_group: DemographicGroup
    skill_focus: str = Field(..., min_length=3, max_length=200)
    location: str = Field(..., min_length=2, max_length=120)
    readiness_status: ReadinessStatus = "verified"
    monthly_income_baseline_inr: int = Field(default=0, ge=0)


class BeneficiaryResponse(UdaanSchema):
    beneficiary_id: str
    ngo_id: str
    full_name: str
    demographic_group: DemographicGroup
    skill_focus: str
    location: str
    readiness_status: ReadinessStatus
    monthly_income_baseline_inr: int
    created_at: str
    updated_at: str
