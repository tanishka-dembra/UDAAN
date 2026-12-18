"""Role-aware dashboard summary endpoint."""

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.repositories.base import get_repositories
from app.schemas.user import UserRole

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", summary="Get platform or role-scoped summary metrics")
def get_dashboard_summary(
    role: UserRole = Query(default="admin", description="Role perspective: donor, ngo, or admin"),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Aggregate high-level Stage 1 metrics across all 5 DynamoDB tables.

    In Stage 2+, role-scoped queries will filter strictly by the authenticated
    user's Cognito/JWT identity and DynamoDB Global Secondary Indexes.
    """
    repos = get_repositories(settings)
    users = repos["users"].list_items()
    assets = repos["assets"].list_items()
    beneficiaries = repos["beneficiaries"].list_items()
    claims = repos["claims"].list_items()
    impact_records = repos["impact"].list_items()

    available_assets = [a for a in assets if a.get("status") == "available"]
    deployed_assets = [a for a in assets if a.get("status") == "deployed"]
    pending_claims = [c for c in claims if c.get("status") == "pending_review"]
    total_asset_value_inr = sum(int(a.get("estimated_value_inr", 0)) for a in assets)
    total_jobs_supported = sum(int(r.get("jobs_supported", 0)) for r in impact_records)
    avg_monthly_income_inr = (
        round(
            sum(int(r.get("monthly_income_inr", 0)) for r in impact_records)
            / len(impact_records)
        )
        if impact_records
        else 0
    )

    return {
        "role": role,
        "data_source": settings.data_source,
        "metrics": {
            "total_users": len(users),
            "total_assets": len(assets),
            "available_assets": len(available_assets),
            "deployed_assets": len(deployed_assets),
            "total_beneficiaries": len(beneficiaries),
            "total_claims": len(claims),
            "pending_claims": len(pending_claims),
            "impact_records_count": len(impact_records),
            "total_asset_value_inr": total_asset_value_inr,
            "total_jobs_supported": total_jobs_supported,
            "avg_monthly_income_inr": avg_monthly_income_inr,
        },
        "recent_assets": assets[:4],
        "recent_claims": claims[:4],
        "recent_impact": impact_records[:4],
    }

