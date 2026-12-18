"""One-time safe Stage 3 reconciliation script for existing DynamoDB records.

Reconciles pre-Stage-3 `udaan_assets` and `udaan_claims` records so every
active claim has the matching asset status (`reserved` or `claimed`) and
`active_claim_id`, while deployed/available assets do not retain stale active
claim references.

Runs in DRY-RUN mode by default. Pass `--apply` to persist conditional updates.

Usage (from backend/ directory):
    python -m app.db.reconcile_stage3
    python -m app.db.reconcile_stage3 --apply
"""

import argparse
from collections import defaultdict
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.db.dynamodb import from_dynamodb_item, get_dynamodb_resource
from app.repositories.base import utc_now_iso

_ACTIVE_CLAIM_STATUSES = {"pending_review", "approved", "in_transit"}


def _scan_all(table) -> list[dict[str, Any]]:
    response = table.scan()
    items = response.get("Items", [])
    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        items.extend(response.get("Items", []))
    return [from_dynamodb_item(item) for item in items]


def plan_reconciliation(
    assets: list[dict[str, Any]],
    claims: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Compute safe Stage 3 asset reconciliation actions without mutating data."""
    active_claims_by_asset: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for claim in claims:
        if claim.get("status") in _ACTIVE_CLAIM_STATUSES:
            active_claims_by_asset[claim["asset_id"]].append(claim)

    actions: list[dict[str, Any]] = []
    conflicts: list[str] = []

    for asset in assets:
        asset_id = asset["asset_id"]
        current_status = asset.get("status")
        current_active_claim_id = asset.get("active_claim_id")
        active_claims = active_claims_by_asset.get(asset_id, [])

        if len(active_claims) > 1:
            claim_ids = ", ".join(c["claim_id"] for c in active_claims)
            conflicts.append(
                f"[CONFLICT] Asset '{asset_id}' has multiple active claims ({claim_ids}). Manual resolution required."
            )
            continue

        if len(active_claims) == 1:
            claim = active_claims[0]
            claim_id = claim["claim_id"]
            expected_status = (
                "reserved" if claim.get("status") == "pending_review" else "claimed"
            )
            if (
                current_status != expected_status
                or current_active_claim_id != claim_id
            ):
                actions.append(
                    {
                        "asset_id": asset_id,
                        "expected_current_status": current_status,
                        "target_status": expected_status,
                        "target_active_claim_id": claim_id,
                        "reason": (
                            f"Sync with active claim '{claim_id}' "
                            f"(claim status '{claim.get('status')}')."
                        ),
                    }
                )
        else:
            if current_active_claim_id is not None:
                actions.append(
                    {
                        "asset_id": asset_id,
                        "expected_current_status": current_status,
                        "target_status": current_status,
                        "target_active_claim_id": None,
                        "reason": "Clear stale active_claim_id (no active claim exists).",
                    }
                )

    return actions, conflicts


def reconcile_dynamodb_stage3(
    apply: bool = False,
    settings: Settings | None = None,
) -> dict[str, int]:
    """Inspect and optionally reconcile Stage 3 asset fields in DynamoDB."""
    cfg = settings or get_settings()
    if cfg.data_source != "dynamodb":
        raise RuntimeError(
            "Stage 3 DynamoDB reconciliation requires DATA_SOURCE='dynamodb'."
        )

    resource = get_dynamodb_resource(cfg)
    assets_table = resource.Table(cfg.dynamodb_assets_table)
    claims_table = resource.Table(cfg.dynamodb_claims_table)

    assets = _scan_all(assets_table)
    claims = _scan_all(claims_table)
    actions, conflicts = plan_reconciliation(assets, claims)

    for conflict in conflicts:
        print(conflict)

    applied_count = 0
    skipped_count = 0
    now = utc_now_iso()

    for action in actions:
        asset_id = action["asset_id"]
        print(
            f"[{'APPLY' if apply else 'DRY-RUN'}] Asset '{asset_id}': "
            f"status {action['expected_current_status']} -> {action['target_status']}, "
            f"active_claim_id -> {action['target_active_claim_id']} ({action['reason']})"
        )
        if not apply:
            continue

        try:
            if action["target_active_claim_id"] is None:
                assets_table.update_item(
                    Key={"asset_id": asset_id},
                    UpdateExpression="SET #updated_at = :now REMOVE #active_claim_id",
                    ConditionExpression="attribute_exists(asset_id) AND #status = :expected",
                    ExpressionAttributeNames={
                        "#status": "status",
                        "#active_claim_id": "active_claim_id",
                        "#updated_at": "updated_at",
                    },
                    ExpressionAttributeValues={
                        ":expected": action["expected_current_status"],
                        ":now": now,
                    },
                )
            else:
                assets_table.update_item(
                    Key={"asset_id": asset_id},
                    UpdateExpression=(
                        "SET #status = :target_status, "
                        "#active_claim_id = :claim_id, "
                        "#updated_at = :now"
                    ),
                    ConditionExpression="attribute_exists(asset_id) AND #status = :expected",
                    ExpressionAttributeNames={
                        "#status": "status",
                        "#active_claim_id": "active_claim_id",
                        "#updated_at": "updated_at",
                    },
                    ExpressionAttributeValues={
                        ":target_status": action["target_status"],
                        ":claim_id": action["target_active_claim_id"],
                        ":expected": action["expected_current_status"],
                        ":now": now,
                    },
                )
            applied_count += 1
        except (ClientError, BotoCoreError) as exc:
            print(f"[SKIPPED] Failed conditional update for '{asset_id}': {exc}")
            skipped_count += 1

    summary = {
        "assets_inspected": len(assets),
        "claims_inspected": len(claims),
        "planned_updates": len(actions),
        "applied_updates": applied_count,
        "skipped_updates": skipped_count,
        "conflicts": len(conflicts),
    }
    print(f"Summary: {summary}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Safely reconcile existing UDAAN DynamoDB assets for Stage 3."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist updates to DynamoDB. Without --apply, runs in dry-run mode.",
    )
    args = parser.parse_args()
    reconcile_dynamodb_stage3(apply=args.apply)


if __name__ == "__main__":
    main()
