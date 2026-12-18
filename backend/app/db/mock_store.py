"""MOCK DATA & MEDIA STORE FOR STAGE 2 LOCAL DEVELOPMENT.

Clearly identified mock/seed data used ONLY when DATA_SOURCE="mock" in .env.
Includes hashed passwords for seeded Donor, NGO, and Admin accounts so local
login/RBAC workflows run identically to DynamoDB mode without AWS credentials.
"""

from copy import deepcopy
import threading
from typing import Any

from app.core.security import hash_password

# Demo password used ONLY for local Stage 2 seeded mock accounts
_DEMO_SEED_HASH = hash_password("Udaan@123")

_INITIAL_MOCK_TABLES: dict[str, dict[str, dict[str, Any]]] = {
    "udaan_users": {
        "usr-donor-01": {
            "user_id": "usr-donor-01",
            "full_name": "Meera Kulkarni",
            "email": "meera@kulkarnitextiles.org",
            "password_hash": _DEMO_SEED_HASH,
            "role": "donor",
            "organization_name": "Kulkarni Apparel Studio",
            "location": "Pune, Maharashtra",
            "status": "active",
            "created_at": "2026-10-02T09:15:00Z",
            "updated_at": "2026-10-02T09:15:00Z",
        },
        "usr-donor-02": {
            "user_id": "usr-donor-02",
            "full_name": "Arvind Patel",
            "email": "arvind@greenharvestfoods.in",
            "password_hash": _DEMO_SEED_HASH,
            "role": "donor",
            "organization_name": "GreenHarvest Agro Foods",
            "location": "Anand, Gujarat",
            "status": "active",
            "created_at": "2026-10-10T11:30:00Z",
            "updated_at": "2026-10-10T11:30:00Z",
        },
        "usr-ngo-01": {
            "user_id": "usr-ngo-01",
            "full_name": "Ananya Sharma",
            "email": "ananya@sakshamlivelihoods.org",
            "password_hash": _DEMO_SEED_HASH,
            "role": "ngo",
            "organization_name": "Saksham Women's Collective",
            "location": "Jaipur, Rajasthan",
            "status": "active",
            "created_at": "2026-09-20T08:00:00Z",
            "updated_at": "2026-09-20T08:00:00Z",
        },
        "usr-ngo-02": {
            "user_id": "usr-ngo-02",
            "full_name": "Raghavendra Nair",
            "email": "raghav@graminudaan.org",
            "password_hash": _DEMO_SEED_HASH,
            "role": "ngo",
            "organization_name": "Gramin Vikas Trust",
            "location": "Kochi, Kerala",
            "status": "pending_verification",
            "created_at": "2026-11-04T14:20:00Z",
            "updated_at": "2026-11-04T14:20:00Z",
        },
        "usr-ngo-03": {
            "user_id": "usr-ngo-03",
            "full_name": "Rohan Thakur",
            "email": "rohan@himachalwinter.org",
            "password_hash": _DEMO_SEED_HASH,
            "role": "ngo",
            "organization_name": "Himachal Winter Relief Collective",
            "location": "Shimla, Himachal Pradesh",
            "status": "active",
            "created_at": "2026-11-10T09:00:00Z",
            "updated_at": "2026-11-10T09:00:00Z",
        },
        "usr-admin-01": {
            "user_id": "usr-admin-01",
            "full_name": "Vikramaditya Rao",
            "email": "admin@udaanbank.org",
            "password_hash": _DEMO_SEED_HASH,
            "role": "admin",
            "organization_name": "UDAAN Foundation",
            "location": "Bengaluru, Karnataka",
            "status": "active",
            "created_at": "2026-09-01T07:00:00Z",
            "updated_at": "2026-09-01T07:00:00Z",
        },
    },
    "udaan_assets": {
        "ast-001": {
            "asset_id": "ast-001",
            "donor_id": "usr-donor-01",
            "title": "Industrial Lockstitch Sewing Machine (Juki DDL-8100)",
            "category": "tailoring",
            "condition": "refurbished",
            "quantity": 3,
            "estimated_value_inr": 66000,
            "location": "Pune, Maharashtra",
            "status": "reserved",
            "active_claim_id": "clm-003",
            "description": "Serviced high-speed lockstitch machines with clutch motors, ready for women's tailoring micro-enterprises.",
            "image_s3_key": None,
            "created_at": "2026-11-12T10:00:00Z",
            "updated_at": "2026-12-08T15:30:00Z",
        },
        "ast-002": {
            "asset_id": "ast-002",
            "donor_id": "usr-donor-02",
            "title": "Cold-Pressed Oil Expeller Unit (15 kg/hr)",
            "category": "food_processing",
            "condition": "good",
            "quantity": 1,
            "estimated_value_inr": 95000,
            "location": "Anand, Gujarat",
            "status": "claimed",
            "active_claim_id": "clm-001",
            "description": "Food-grade stainless steel expeller suitable for rural SHG sesame and groundnut oil production.",
            "image_s3_key": None,
            "created_at": "2026-11-14T09:30:00Z",
            "updated_at": "2026-11-28T12:15:00Z",
        },
        "ast-003": {
            "asset_id": "ast-003",
            "donor_id": "usr-donor-01",
            "title": "Refurbished Business Laptops for Youth Design Lab",
            "category": "digital_tools",
            "condition": "refurbished",
            "quantity": 4,
            "estimated_value_inr": 88000,
            "location": "Pune, Maharashtra",
            "status": "deployed",
            "active_claim_id": None,
            "description": "16GB RAM laptops prepped for freelance graphic design, bookkeeping, and e-commerce cataloging.",
            "image_s3_key": None,
            "created_at": "2026-10-18T11:45:00Z",
            "updated_at": "2026-11-20T16:00:00Z",
        },
        "ast-004": {
            "asset_id": "ast-004",
            "donor_id": "usr-donor-02",
            "title": "Solar-Powered Milk Chilling & Testing Kit",
            "category": "dairy",
            "condition": "new",
            "quantity": 2,
            "estimated_value_inr": 110000,
            "location": "Anand, Gujarat",
            "status": "available",
            "active_claim_id": None,
            "description": "Portable solar-assisted chiller and fat-testing unit for village dairy cooperatives.",
            "image_s3_key": None,
            "created_at": "2026-12-01T08:10:00Z",
            "updated_at": "2026-12-01T08:10:00Z",
        },
        "ast-005": {
            "asset_id": "ast-005",
            "donor_id": "usr-donor-01",
            "title": "Heavy-Duty Woollen Blankets & Thermal Quilts Bundle (50 Units)",
            "category": "winter_blankets",
            "condition": "new",
            "quantity": 50,
            "estimated_value_inr": 45000,
            "location": "New Delhi, Delhi",
            "status": "available",
            "active_claim_id": None,
            "description": "Sub-zero thermal fleece blankets and stitched quilts ready for immediate night-shelter dispatch during cold waves.",
            "image_s3_key": None,
            "created_at": "2026-12-17T09:00:00Z",
            "updated_at": "2026-12-17T09:00:00Z",
        },
        "ast-006": {
            "asset_id": "ast-006",
            "donor_id": "usr-donor-02",
            "title": "Insulated Winter Jackets & Solar Shelter Heaters Pack",
            "category": "warm_clothing",
            "condition": "good",
            "quantity": 35,
            "estimated_value_inr": 72000,
            "location": "Chandigarh, Punjab",
            "status": "available",
            "active_claim_id": None,
            "description": "Windproof winter parkas paired with rechargeable solar-assisted space heaters for mountain and highway shelters.",
            "image_s3_key": None,
            "created_at": "2026-12-18T08:30:00Z",
            "updated_at": "2026-12-18T08:30:00Z",
        },
    },
    "udaan_beneficiaries": {
        "ben-001": {
            "beneficiary_id": "ben-001",
            "ngo_id": "usr-ngo-01",
            "full_name": "Kavita Devi",
            "demographic_group": "woman_entrepreneur",
            "skill_focus": "Commercial tailoring & school uniform stitching",
            "location": "Sanganer, Jaipur",
            "readiness_status": "verified",
            "monthly_income_baseline_inr": 4200,
            "created_at": "2026-10-15T10:00:00Z",
            "updated_at": "2026-11-10T10:00:00Z",
        },
        "ben-002": {
            "beneficiary_id": "ben-002",
            "ngo_id": "usr-ngo-01",
            "full_name": "Ujjwala Mahila SHG (6 Members)",
            "demographic_group": "self_help_group",
            "skill_focus": "Cold-pressed spice and edible oil packaging",
            "location": "Bassi, Rajasthan",
            "readiness_status": "matched",
            "monthly_income_baseline_inr": 18000,
            "created_at": "2026-10-22T09:00:00Z",
            "updated_at": "2026-11-28T12:15:00Z",
        },
        "ben-003": {
            "beneficiary_id": "ben-003",
            "ngo_id": "usr-ngo-02",
            "full_name": "Farhan Siddiqui",
            "demographic_group": "youth",
            "skill_focus": "Digital bookkeeping & local e-commerce onboarding",
            "location": "Aluva, Kerala",
            "readiness_status": "active",
            "monthly_income_baseline_inr": 5500,
            "created_at": "2026-10-05T13:20:00Z",
            "updated_at": "2026-11-20T16:00:00Z",
        },
        "ben-004": {
            "beneficiary_id": "ben-004",
            "ngo_id": "usr-ngo-01",
            "full_name": "Kashmiri Gate Rain Basera Shelter (120 Beds)",
            "demographic_group": "winter_shelter",
            "skill_focus": "Winter night shelter blanket & thermal kit distribution",
            "location": "New Delhi, Delhi",
            "readiness_status": "verified",
            "monthly_income_baseline_inr": 0,
            "created_at": "2026-12-16T10:00:00Z",
            "updated_at": "2026-12-16T10:00:00Z",
        },
        "ben-005": {
            "beneficiary_id": "ben-005",
            "ngo_id": "usr-ngo-03",
            "full_name": "Shimla Ridge Winter Care Shelter",
            "demographic_group": "winter_shelter",
            "skill_focus": "Cold-wave woollen blankets & insulated jackets outreach",
            "location": "Shimla, Himachal Pradesh",
            "readiness_status": "verified",
            "monthly_income_baseline_inr": 0,
            "created_at": "2026-12-16T11:30:00Z",
            "updated_at": "2026-12-16T11:30:00Z",
        },
    },
    "udaan_claims": {
        "clm-001": {
            "claim_id": "clm-001",
            "asset_id": "ast-002",
            "ngo_id": "usr-ngo-01",
            "beneficiary_id": "ben-002",
            "status": "approved",
            "purpose_summary": "Deploying oil expeller for Ujjwala SHG local mustard & sesame co-op.",
            "requested_at": "2026-11-24T11:00:00Z",
            "updated_at": "2026-11-28T12:15:00Z",
        },
        "clm-002": {
            "claim_id": "clm-002",
            "asset_id": "ast-003",
            "ngo_id": "usr-ngo-02",
            "beneficiary_id": "ben-003",
            "status": "delivered",
            "purpose_summary": "Youth digital micro-agency workstation setup in Aluva community center.",
            "requested_at": "2026-11-01T09:45:00Z",
            "updated_at": "2026-11-20T16:00:00Z",
        },
        "clm-003": {
            "claim_id": "clm-003",
            "asset_id": "ast-001",
            "ngo_id": "usr-ngo-01",
            "beneficiary_id": "ben-001",
            "status": "pending_review",
            "purpose_summary": "Uniform stitching contract fulfillment for 3 nearby primary schools.",
            "requested_at": "2026-12-08T15:30:00Z",
            "updated_at": "2026-12-08T15:30:00Z",
        },
    },
    "udaan_impact_records": {
        "imp-001": {
            "impact_id": "imp-001",
            "claim_id": "clm-002",
            "asset_id": "ast-003",
            "beneficiary_id": "ben-003",
            "ngo_id": "usr-ngo-02",
            "reporting_month": "2026-11",
            "monthly_income_inr": 14800,
            "baseline_income_inr": 5500,
            "jobs_supported": 2,
            "sustainability_status": "on_track",
            "milestone_note": "Onboarded 9 neighborhood artisan shops to catalog inventory online.",
            "recorded_at": "2026-11-30T17:00:00Z",
        },
        "imp-002": {
            "impact_id": "imp-002",
            "claim_id": "clm-002",
            "asset_id": "ast-003",
            "beneficiary_id": "ben-003",
            "ngo_id": "usr-ngo-02",
            "reporting_month": "2026-12",
            "monthly_income_inr": 18200,
            "baseline_income_inr": 5500,
            "jobs_supported": 3,
            "sustainability_status": "graduated",
            "milestone_note": "Sustained 3x income growth; added part-time data entry trainee.",
            "recorded_at": "2026-12-15T17:00:00Z",
        },
    },
}


class MockDataStore:
    """In-memory Stage 2/3 table & media store mimicking DynamoDB and S3.

    Concurrency note:
    `self._lock` provides an in-process threading.RLock for local `DATA_SOURCE="mock"`
    simulation so concurrent threads in a single backend process cannot reserve the
    same asset. Production concurrency guarantees are enforced atomically across
    processes and containers by Amazon DynamoDB `TransactWriteItems`.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._tables = deepcopy(_INITIAL_MOCK_TABLES)
        self._media: dict[str, dict[str, Any]] = {}

    @property
    def lock(self) -> threading.RLock:
        return self._lock

    def get_table(self, table_name: str) -> dict[str, dict[str, Any]]:
        with self._lock:
            if table_name not in self._tables:
                self._tables[table_name] = {}
            return self._tables[table_name]

    def put_media(self, object_key: str, content: bytes, content_type: str) -> None:
        with self._lock:
            self._media[object_key] = {"content": content, "content_type": content_type}

    def get_media(self, object_key: str) -> dict[str, Any] | None:
        with self._lock:
            return self._media.get(object_key)

    def reset(self) -> None:
        """Reset tables and mock media objects back to clean seed state."""
        with self._lock:
            self._tables = deepcopy(_INITIAL_MOCK_TABLES)
            self._media = {}


mock_store = MockDataStore()
