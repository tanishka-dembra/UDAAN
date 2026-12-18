"""Domain service coordinating ownership checks, DynamoDB queries, and lifecycles."""

from typing import Any

from app.core.exceptions import ConflictError, ForbiddenError
from app.repositories.base import ClaimTransactionRepository, TableRepository, utc_now_iso
from app.schemas.asset import AssetCreate, AssetStatus
from app.schemas.beneficiary import BeneficiaryCreate
from app.schemas.claim import ClaimCreate, ClaimStatus
from app.schemas.impact import ImpactRecordCreate
from app.schemas.user import UserStatus
from app.services.auth_service import sanitize_user
from app.services.storage_service import StorageService

_ALLOWED_CLAIM_TRANSITIONS: dict[str, set[str]] = {
    "pending_review": {"approved", "rejected"},
    "approved": {"in_transit", "delivered"},
    "in_transit": {"delivered"},
    "delivered": set(),
    "rejected": set(),
}


class DomainService:
    """Business logic for Users, Assets, Beneficiaries, Claims, and Impact."""

    def __init__(
        self,
        repos: dict[str, TableRepository],
        storage: StorageService,
    ) -> None:
        self.repos = repos
        self.storage = storage
        self.claim_tx = ClaimTransactionRepository(repos)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def enrich_asset(self, asset: dict[str, Any]) -> dict[str, Any]:
        """Attach a short-lived image view URL if `image_s3_key` is present."""
        enriched = dict(asset)
        enriched["image_url"] = self.storage.get_view_url(
            asset["asset_id"], asset.get("image_s3_key")
        )
        return enriched

    def assert_can_manage_asset(
        self, asset_id: str, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        """Ensure only the owning Donor or an Admin can mutate an asset."""
        asset = self.repos["assets"].get_by_id(asset_id)
        role = current_user.get("role")
        if role == "admin":
            return asset
        if role == "donor" and asset.get("donor_id") == current_user.get("user_id"):
            return asset
        raise ForbiddenError("You can only modify or upload images for your own assets.")

    # ------------------------------------------------------------------
    # Users (Admin governance)
    # ------------------------------------------------------------------
    def list_users(
        self, role: str | None = None, status_filter: str | None = None
    ) -> list[dict[str, Any]]:
        if role and not status_filter:
            items = self.repos["users"].query_by_index("role-index", "role", role)
        else:
            items = self.repos["users"].list_items({"role": role, "status": status_filter})
        return [sanitize_user(u) for u in items]

    def get_user(self, user_id: str, current_user: dict[str, Any]) -> dict[str, Any]:
        if current_user["role"] != "admin" and current_user["user_id"] != user_id:
            raise ForbiddenError("You can only view your own user profile.")
        return sanitize_user(self.repos["users"].get_by_id(user_id))

    def update_user_status(
        self, user_id: str, next_status: UserStatus, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        if user_id == current_user["user_id"] and next_status == "suspended":
            raise ConflictError("Admins cannot suspend their own active account.")
        updated = self.repos["users"].update_fields(
            user_id, {"status": next_status, "updated_at": utc_now_iso()}
        )
        return sanitize_user(updated)

    # ------------------------------------------------------------------
    # Assets
    # ------------------------------------------------------------------
    def list_assets(
        self,
        current_user: dict[str, Any],
        category: str | None = None,
        status_filter: str | None = None,
        donor_id: str | None = None,
        mine: bool = False,
    ) -> list[dict[str, Any]]:
        effective_donor_id = current_user["user_id"] if mine else donor_id
        if effective_donor_id and not category and not status_filter:
            items = self.repos["assets"].query_by_index(
                "donor-index", "donor_id", effective_donor_id
            )
        else:
            items = self.repos["assets"].list_items(
                {
                    "category": category,
                    "status": status_filter,
                    "donor_id": effective_donor_id,
                }
            )
        return [self.enrich_asset(item) for item in items]

    def get_asset(self, asset_id: str) -> dict[str, Any]:
        return self.enrich_asset(self.repos["assets"].get_by_id(asset_id))

    def create_asset(
        self, payload: AssetCreate, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        if current_user["role"] == "donor":
            donor_id = current_user["user_id"]
        else:
            donor_id = payload.donor_id or current_user["user_id"]
            self.repos["users"].get_by_id(donor_id)

        now = utc_now_iso()
        record = {
            **payload.model_dump(exclude={"donor_id"}),
            "donor_id": donor_id,
            "status": "available",
            "active_claim_id": None,
            "created_at": now,
            "updated_at": now,
        }
        return self.enrich_asset(self.repos["assets"].create_item(record))

    def update_asset_status(
        self, asset_id: str, next_status: AssetStatus, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        self.assert_can_manage_asset(asset_id, current_user)
        updated = self.claim_tx.update_asset_availability(
            asset_id=asset_id,
            next_status=next_status,
            now=utc_now_iso(),
        )
        return self.enrich_asset(updated)

    def attach_asset_image(
        self, asset_id: str, object_key: str, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        self.assert_can_manage_asset(asset_id, current_user)
        self.storage.verify_object_exists(asset_id, object_key)
        updated = self.repos["assets"].update_fields(
            asset_id, {"image_s3_key": object_key, "updated_at": utc_now_iso()}
        )
        return self.enrich_asset(updated)

    # ------------------------------------------------------------------
    # Beneficiaries
    # ------------------------------------------------------------------
    def list_beneficiaries(
        self,
        current_user: dict[str, Any],
        ngo_id: str | None = None,
        demographic_group: str | None = None,
        readiness_status: str | None = None,
    ) -> list[dict[str, Any]]:
        scoped_ngo_id = (
            current_user["user_id"] if current_user["role"] == "ngo" else ngo_id
        )
        if scoped_ngo_id and not demographic_group and not readiness_status:
            return self.repos["beneficiaries"].query_by_index(
                "ngo-index", "ngo_id", scoped_ngo_id
            )
        return self.repos["beneficiaries"].list_items(
            {
                "ngo_id": scoped_ngo_id,
                "demographic_group": demographic_group,
                "readiness_status": readiness_status,
            }
        )

    def get_beneficiary(
        self, beneficiary_id: str, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        ben = self.repos["beneficiaries"].get_by_id(beneficiary_id)
        if current_user["role"] == "ngo" and ben.get("ngo_id") != current_user["user_id"]:
            raise ForbiddenError("You can only view beneficiaries registered under your NGO.")
        return ben

    def create_beneficiary(
        self, payload: BeneficiaryCreate, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        if current_user["role"] == "ngo":
            ngo_id = current_user["user_id"]
        else:
            ngo_id = payload.ngo_id or current_user["user_id"]
            self.repos["users"].get_by_id(ngo_id)

        now = utc_now_iso()
        record = {
            **payload.model_dump(exclude={"ngo_id"}),
            "ngo_id": ngo_id,
            "created_at": now,
            "updated_at": now,
        }
        return self.repos["beneficiaries"].create_item(record)

    # ------------------------------------------------------------------
    # Claims
    # ------------------------------------------------------------------
    def _donor_asset_ids(self, donor_id: str) -> set[str]:
        assets = self.repos["assets"].query_by_index("donor-index", "donor_id", donor_id)
        return {a["asset_id"] for a in assets}

    def list_claims(
        self,
        current_user: dict[str, Any],
        ngo_id: str | None = None,
        asset_id: str | None = None,
        status_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        role = current_user["role"]
        if role == "ngo":
            items = self.repos["claims"].query_by_index(
                "ngo-status-index", "ngo_id", current_user["user_id"]
            )
            return [
                c
                for c in items
                if (asset_id is None or c.get("asset_id") == asset_id)
                and (status_filter is None or c.get("status") == status_filter)
            ]

        if role == "donor":
            donor_assets = self._donor_asset_ids(current_user["user_id"])
            items = self.repos["claims"].list_items(
                {"asset_id": asset_id, "status": status_filter}
            )
            return [c for c in items if c.get("asset_id") in donor_assets]

        return self.repos["claims"].list_items(
            {"ngo_id": ngo_id, "asset_id": asset_id, "status": status_filter}
        )

    def get_claim(self, claim_id: str, current_user: dict[str, Any]) -> dict[str, Any]:
        claim = self.repos["claims"].get_by_id(claim_id)
        role = current_user["role"]
        if role == "admin":
            return claim
        if role == "ngo" and claim.get("ngo_id") == current_user["user_id"]:
            return claim
        if role == "donor":
            asset = self.repos["assets"].get_by_id(claim["asset_id"])
            if asset.get("donor_id") == current_user["user_id"]:
                return claim
        raise ForbiddenError("You do not have permission to view this claim.")

    def create_claim(
        self, payload: ClaimCreate, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        role = current_user.get("role")
        if role == "ngo":
            if current_user.get("status") != "active":
                raise ForbiddenError(
                    "Your NGO account is pending Admin verification before submitting claims."
                )
            # Always derive ngo_id from the authenticated JWT user, never client input
            ngo_id = current_user["user_id"]
        elif role == "admin":
            ngo_id = payload.ngo_id or current_user["user_id"]
            ngo_user = self.repos["users"].get_by_id(ngo_id)
            if ngo_user.get("status") != "active":
                raise ConflictError("Target NGO account must be active before claiming.")
            if payload.ngo_id and ngo_user.get("role") != "ngo":
                raise ConflictError("Claims must target an active NGO account.")
        else:
            raise ForbiddenError("Only active NGOs or Admins can submit asset claims.")

        beneficiary = self.repos["beneficiaries"].get_by_id(payload.beneficiary_id)
        if beneficiary.get("ngo_id") != ngo_id:
            raise ForbiddenError(
                "You can only claim assets for beneficiaries registered under your NGO."
            )

        # Prior read validates existence; actual concurrency safety is enforced
        # atomically by DynamoDB TransactWriteItems (or mock lock critical section).
        asset = self.repos["assets"].get_by_id(payload.asset_id)
        if asset.get("status") != "available":
            raise ConflictError("This asset is no longer available for claiming.")

        now = utc_now_iso()
        claim_payload = {
            **payload.model_dump(exclude={"ngo_id", "asset_id"}),
            "ngo_id": ngo_id,
        }
        return self.claim_tx.reserve_asset_and_create_claim(
            asset_id=payload.asset_id,
            claim_payload=claim_payload,
            now=now,
        )

    def update_claim_status(
        self, claim_id: str, next_status: ClaimStatus, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        claim = self.repos["claims"].get_by_id(claim_id)
        role = current_user.get("role")

        if role == "ngo":
            if claim.get("ngo_id") != current_user["user_id"]:
                raise ForbiddenError("You can only update your own NGO claims.")
            if next_status != "delivered":
                raise ForbiddenError(
                    "NGOs may only mark an approved or in-transit claim as delivered."
                )
        elif role != "admin":
            raise ForbiddenError("Only Admins or the claiming NGO can update claim status.")

        current_status = claim.get("status", "")
        if next_status not in _ALLOWED_CLAIM_TRANSITIONS.get(current_status, set()):
            raise ConflictError(
                f"Cannot transition claim from '{current_status}' to '{next_status}'."
            )

        return self.claim_tx.transition_claim_lifecycle(
            claim=claim,
            next_status=next_status,
            now=utc_now_iso(),
        )

    # ------------------------------------------------------------------
    # Impact Records
    # ------------------------------------------------------------------
    def list_impact(
        self,
        current_user: dict[str, Any],
        ngo_id: str | None = None,
        beneficiary_id: str | None = None,
        asset_id: str | None = None,
    ) -> list[dict[str, Any]]:
        role = current_user["role"]
        if role == "ngo":
            return self.repos["impact"].list_items(
                {
                    "ngo_id": current_user["user_id"],
                    "beneficiary_id": beneficiary_id,
                    "asset_id": asset_id,
                }
            )
        if role == "donor":
            donor_assets = self._donor_asset_ids(current_user["user_id"])
            items = self.repos["impact"].list_items(
                {"beneficiary_id": beneficiary_id, "asset_id": asset_id}
            )
            return [r for r in items if r.get("asset_id") in donor_assets]

        return self.repos["impact"].list_items(
            {"ngo_id": ngo_id, "beneficiary_id": beneficiary_id, "asset_id": asset_id}
        )

    def create_impact(
        self, payload: ImpactRecordCreate, current_user: dict[str, Any]
    ) -> dict[str, Any]:
        claim = self.repos["claims"].get_by_id(payload.claim_id)
        if current_user["role"] == "ngo" and claim.get("ngo_id") != current_user["user_id"]:
            raise ForbiddenError("You can only record impact for your own NGO's claims.")

        if claim.get("status") not in {"approved", "in_transit", "delivered"}:
            raise ConflictError(
                "Impact can only be recorded once a claim is approved or delivered."
            )

        beneficiary = self.repos["beneficiaries"].get_by_id(claim["beneficiary_id"])
        baseline = (
            payload.baseline_income_inr
            if payload.baseline_income_inr is not None
            else int(beneficiary.get("monthly_income_baseline_inr", 0))
        )

        record = {
            "claim_id": claim["claim_id"],
            "asset_id": payload.asset_id or claim["asset_id"],
            "beneficiary_id": payload.beneficiary_id or claim["beneficiary_id"],
            "ngo_id": claim["ngo_id"],
            "reporting_month": payload.reporting_month,
            "monthly_income_inr": payload.monthly_income_inr,
            "baseline_income_inr": baseline,
            "jobs_supported": payload.jobs_supported,
            "sustainability_status": payload.sustainability_status,
            "milestone_note": payload.milestone_note,
            "recorded_at": utc_now_iso(),
        }
        return self.repos["impact"].create_item(record)

    # ------------------------------------------------------------------
    # Role-scoped Dashboard Summary
    # ------------------------------------------------------------------
    def get_dashboard_summary(self, current_user: dict[str, Any], data_source: str) -> dict:
        role = current_user["role"]
        assets = self.list_assets(current_user, mine=(role == "donor"))
        claims = self.list_claims(current_user)
        impact = self.list_impact(current_user)
        beneficiaries = (
            self.list_beneficiaries(current_user)
            if role in {"ngo", "admin"}
            else []
        )
        users_count = (
            len(self.repos["users"].list_items()) if role == "admin" else 0
        )

        available_assets = (
            self.list_assets(current_user, status_filter="available")
            if role == "ngo"
            else [a for a in assets if a.get("status") == "available"]
        )
        deployed_assets = [a for a in assets if a.get("status") == "deployed"]
        pending_claims = [c for c in claims if c.get("status") == "pending_review"]
        total_asset_value_inr = sum(int(a.get("estimated_value_inr", 0)) for a in assets)
        total_jobs_supported = sum(int(r.get("jobs_supported", 0)) for r in impact)
        avg_monthly_income_inr = (
            round(
                sum(int(r.get("monthly_income_inr", 0)) for r in impact) / len(impact)
            )
            if impact
            else 0
        )

        return {
            "role": role,
            "user_id": current_user["user_id"],
            "data_source": data_source,
            "metrics": {
                "total_users": users_count,
                "total_assets": len(assets),
                "available_assets": len(available_assets),
                "deployed_assets": len(deployed_assets),
                "total_beneficiaries": len(beneficiaries),
                "total_claims": len(claims),
                "pending_claims": len(pending_claims),
                "impact_records_count": len(impact),
                "total_asset_value_inr": total_asset_value_inr,
                "total_jobs_supported": total_jobs_supported,
                "avg_monthly_income_inr": avg_monthly_income_inr,
            },
            "recent_assets": assets[:4],
            "recent_claims": claims[:4],
            "recent_impact": impact[:4],
        }

