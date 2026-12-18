"""Stage 3 comprehensive tests for Atomic Asset Claiming & Lifecycle Safety.

Covers:
- Atomic claim reservation (`available` -> `reserved` + `active_claim_id`)
- Conflict cases (reserved, claimed, deployed, maintenance, duplicate claim)
- RBAC & ownership security (active NGO check, beneficiary ownership, ngo_id spoofing)
- Genuine concurrent mock-mode execution with threads and synchronization barrier
- Lifecycle transitions (approval, in_transit, delivery, rejection, invalid/stale transitions)
- Rollback/no-partial-state guarantees when a transaction fails
- DynamoDB `TransactWriteItems` request structure & error differentiation via mocked boto3
- Stage 3 DynamoDB reconciliation planner
"""

from concurrent.futures import ThreadPoolExecutor
import threading
from unittest.mock import MagicMock, patch

from botocore.exceptions import BotoCoreError, ClientError
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.mock_store import mock_store
from app.db.reconcile_stage3 import plan_reconciliation
from app.main import app
from app.repositories.base import get_repositories
from app.services.domain_service import DomainService
from app.services.storage_service import StorageService

client = TestClient(app)


def setup_function() -> None:
    """Reset in-memory mock data and media before every test."""
    mock_store.reset()


def _login_header(email: str, password: str = "Udaan@123") -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _create_active_ngo_with_beneficiary(
    email: str, org_name: str, ben_name: str
) -> tuple[dict[str, str], str, str]:
    admin_headers = _login_header("admin@udaanbank.org")
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": org_name,
            "email": email,
            "password": "NgoPassword!99",
            "role": "ngo",
            "organization_name": org_name,
            "location": "Jaipur, Rajasthan",
        },
    )
    assert reg.status_code == 201, reg.text
    ngo_id = reg.json()["user"]["user_id"]
    ngo_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    verify = client.patch(
        f"/api/v1/users/{ngo_id}/status",
        json={"status": "active"},
        headers=admin_headers,
    )
    assert verify.status_code == 200, verify.text

    ben = client.post(
        "/api/v1/beneficiaries",
        json={
            "full_name": ben_name,
            "demographic_group": "woman_entrepreneur",
            "skill_focus": "Dairy & rural micro-enterprise",
            "location": "Jaipur, Rajasthan",
            "monthly_income_baseline_inr": 4500,
        },
        headers=ngo_headers,
    )
    assert ben.status_code == 201, ben.text
    return ngo_headers, ngo_id, ben.json()["beneficiary_id"]


# ---------------------------------------------------------------------------
# 1. Normal Claim Creation & Conflict Cases
# ---------------------------------------------------------------------------
def test_claim_creation_reserves_available_asset_immediately() -> None:
    ngo_headers = _login_header("ananya@sakshamlivelihoods.org")

    resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Equip village dairy cooperative with solar chiller.",
        },
        headers=ngo_headers,
    )
    assert resp.status_code == 201, resp.text
    claim = resp.json()
    assert claim["status"] == "pending_review"
    assert claim["asset_id"] == "ast-004"
    assert claim["ngo_id"] == "usr-ngo-01"

    asset = client.get("/api/v1/assets/ast-004", headers=ngo_headers).json()
    assert asset["status"] == "reserved"
    assert asset["active_claim_id"] == claim["claim_id"]


def test_conflict_cases_for_reserved_claimed_deployed_maintenance_and_duplicates() -> None:
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    ngo2_headers, _ngo2_id, ngo2_ben_id = _create_active_ngo_with_beneficiary(
        "ngo2@udaantest.org", "Pragati Collective", "Sita Devi"
    )
    donor_headers = _login_header("arvind@greenharvestfoods.in")

    # 1. Seeded reserved asset (ast-001) cannot be claimed
    reserved_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-001",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Attempting to claim an already reserved asset.",
        },
        headers=ngo2_headers,
    )
    assert reserved_resp.status_code == 409
    assert reserved_resp.json()["error"]["code"] == "CONFLICT_ERROR"

    # 2. Seeded claimed asset (ast-002) cannot be claimed
    claimed_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-002",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Attempting to claim an already claimed asset.",
        },
        headers=ngo2_headers,
    )
    assert claimed_resp.status_code == 409

    # 3. Seeded deployed asset (ast-003) cannot be claimed
    deployed_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-003",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Attempting to claim a deployed asset.",
        },
        headers=ngo2_headers,
    )
    assert deployed_resp.status_code == 409

    # 4. Asset under maintenance cannot be claimed
    maint_asset_resp = client.post(
        "/api/v1/assets",
        json={
            "title": "Grain Mill Unit",
            "category": "food_processing",
            "condition": "good",
            "quantity": 1,
            "estimated_value_inr": 40000,
            "location": "Anand, Gujarat",
            "description": "Multi-grain flour mill under servicing.",
        },
        headers=donor_headers,
    )
    assert maint_asset_resp.status_code == 201
    maint_asset_id = maint_asset_resp.json()["asset_id"]
    set_maint = client.patch(
        f"/api/v1/assets/{maint_asset_id}/status",
        json={"status": "maintenance"},
        headers=donor_headers,
    )
    assert set_maint.status_code == 200
    assert set_maint.json()["status"] == "maintenance"

    claim_maint = client.post(
        "/api/v1/claims",
        json={
            "asset_id": maint_asset_id,
            "beneficiary_id": "ben-001",
            "purpose_summary": "Should fail while asset is in maintenance.",
        },
        headers=ngo1_headers,
    )
    assert claim_maint.status_code == 409

    # 5. NGO1 claims ast-004 -> same NGO claiming again & second NGO claiming both get 409
    first = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Primary NGO claim on available solar chiller.",
        },
        headers=ngo1_headers,
    )
    assert first.status_code == 201

    same_ngo_dup = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Same NGO duplicate claim attempt.",
        },
        headers=ngo1_headers,
    )
    assert same_ngo_dup.status_code == 409

    second_ngo_dup = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Second NGO claim attempt on reserved asset.",
        },
        headers=ngo2_headers,
    )
    assert second_ngo_dup.status_code == 409


# ---------------------------------------------------------------------------
# 2. Permissions & Ownership Security
# ---------------------------------------------------------------------------
def test_claim_permissions_and_ownership_enforcement() -> None:
    unverified_ngo_headers = _login_header("raghav@graminudaan.org")
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    donor_headers = _login_header("meera@kulkarnitextiles.org")

    # Unverified NGO cannot claim
    unverified_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-003",
            "purpose_summary": "Unverified NGO should be blocked.",
        },
        headers=unverified_ngo_headers,
    )
    assert unverified_resp.status_code == 403

    # NGO cannot claim for another NGO's beneficiary
    cross_ben_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-003",
            "purpose_summary": "Cross-NGO beneficiary should be blocked.",
        },
        headers=ngo1_headers,
    )
    assert cross_ben_resp.status_code == 403

    # NGO cannot spoof ngo_id in request body
    spoof_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "ngo_id": "usr-ngo-02",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Client-supplied ngo_id must be ignored for NGO role.",
        },
        headers=ngo1_headers,
    )
    assert spoof_resp.status_code == 201
    assert spoof_resp.json()["ngo_id"] == "usr-ngo-01"

    # Donor cannot submit claims or update claim status
    donor_claim = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Donor cannot submit claims.",
        },
        headers=donor_headers,
    )
    assert donor_claim.status_code == 403

    donor_update = client.patch(
        "/api/v1/claims/clm-003/status",
        json={"status": "approved"},
        headers=donor_headers,
    )
    assert donor_update.status_code == 403

    # NGO cannot approve or reject its own claim
    ngo_approve = client.patch(
        "/api/v1/claims/clm-003/status",
        json={"status": "approved"},
        headers=ngo1_headers,
    )
    assert ngo_approve.status_code == 403

    ngo_reject = client.patch(
        "/api/v1/claims/clm-003/status",
        json={"status": "rejected"},
        headers=ngo1_headers,
    )
    assert ngo_reject.status_code == 403


# ---------------------------------------------------------------------------
# 3. Genuine Concurrent Claim Execution (Mock Mode Thread Safety)
# ---------------------------------------------------------------------------
def test_concurrent_claims_for_same_asset_allow_exactly_one_winner() -> None:
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    ngo2_headers, _ngo2_id, ngo2_ben_id = _create_active_ngo_with_beneficiary(
        "concurrent.ngo2@udaan.org", "Concurrent NGO Two", "Meena Kumari"
    )

    # Confirm both NGOs see ast-004 as available before the race
    assert (
        client.get("/api/v1/assets/ast-004", headers=ngo1_headers).json()["status"]
        == "available"
    )
    assert (
        client.get("/api/v1/assets/ast-004", headers=ngo2_headers).json()["status"]
        == "available"
    )

    barrier = threading.Barrier(2)

    def submit_claim(headers: dict[str, str], ben_id: str, label: str):
        local_client = TestClient(app)
        barrier.wait(timeout=5)
        return local_client.post(
            "/api/v1/claims",
            json={
                "asset_id": "ast-004",
                "beneficiary_id": ben_id,
                "purpose_summary": f"Concurrent claim request from {label}.",
            },
            headers=headers,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut1 = pool.submit(submit_claim, ngo1_headers, "ben-001", "NGO1")
        fut2 = pool.submit(submit_claim, ngo2_headers, ngo2_ben_id, "NGO2")
        res1 = fut1.result(timeout=10)
        res2 = fut2.result(timeout=10)

    statuses = sorted([res1.status_code, res2.status_code])
    assert statuses == [201, 409], f"Expected [201, 409], got {statuses}"

    winner_resp = res1 if res1.status_code == 201 else res2
    loser_resp = res2 if res1.status_code == 201 else res1

    assert loser_resp.json()["error"]["code"] == "CONFLICT_ERROR"
    winning_claim_id = winner_resp.json()["claim_id"]

    # Exactly one claim exists for ast-004 and ast-004 is reserved by that claim
    admin_headers = _login_header("admin@udaanbank.org")
    claims_for_asset = client.get(
        "/api/v1/claims", params={"asset_id": "ast-004"}, headers=admin_headers
    ).json()["items"]
    assert len(claims_for_asset) == 1
    assert claims_for_asset[0]["claim_id"] == winning_claim_id

    asset = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset["status"] == "reserved"
    assert asset["active_claim_id"] == winning_claim_id


# ---------------------------------------------------------------------------
# 4. Full Lifecycle Integration & Rejection Re-Claim Flows
# ---------------------------------------------------------------------------
def test_full_lifecycle_after_concurrent_win_and_invalid_transitions() -> None:
    admin_headers = _login_header("admin@udaanbank.org")
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    ngo2_headers, _ngo2_id, ngo2_ben_id = _create_active_ngo_with_beneficiary(
        "lifecycle.ngo2@udaan.org", "Lifecycle NGO Two", "Rekha Devi"
    )

    # 1. NGO1 claims ast-004; NGO2 loses with 409
    r1 = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Deploying solar milk chiller to Sanganer women's dairy.",
        },
        headers=ngo1_headers,
    )
    assert r1.status_code == 201
    claim_id = r1.json()["claim_id"]

    r2 = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Second NGO loses race.",
        },
        headers=ngo2_headers,
    )
    assert r2.status_code == 409

    # Invalid jumps from pending_review directly to in_transit or delivered fail
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "in_transit"},
            headers=admin_headers,
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "delivered"},
            headers=ngo1_headers,
        ).status_code
        == 409
    )

    # 2. Admin approves -> asset becomes claimed, beneficiary becomes matched
    approve = client.patch(
        f"/api/v1/claims/{claim_id}/status",
        json={"status": "approved"},
        headers=admin_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"
    asset_claimed = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_claimed["status"] == "claimed"
    assert asset_claimed["active_claim_id"] == claim_id
    ben_matched = client.get("/api/v1/beneficiaries/ben-001", headers=admin_headers).json()
    assert ben_matched["readiness_status"] == "matched"

    # Repeated approval and post-approval rejection must fail
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "approved"},
            headers=admin_headers,
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "rejected"},
            headers=admin_headers,
        ).status_code
        == 409
    )

    # 3. Admin marks in_transit -> asset stays claimed with same active_claim_id
    transit = client.patch(
        f"/api/v1/claims/{claim_id}/status",
        json={"status": "in_transit"},
        headers=admin_headers,
    )
    assert transit.status_code == 200
    assert transit.json()["status"] == "in_transit"
    asset_transit = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_transit["status"] == "claimed"
    assert asset_transit["active_claim_id"] == claim_id

    # 4. NGO confirms delivery -> asset becomes deployed, active_claim_id cleared, ben active
    deliver = client.patch(
        f"/api/v1/claims/{claim_id}/status",
        json={"status": "delivered"},
        headers=ngo1_headers,
    )
    assert deliver.status_code == 200
    assert deliver.json()["status"] == "delivered"

    asset_deployed = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_deployed["status"] == "deployed"
    assert asset_deployed["active_claim_id"] is None
    ben_active = client.get("/api/v1/beneficiaries/ben-001", headers=admin_headers).json()
    assert ben_active["readiness_status"] == "active"

    # Repeated delivery or rejection after delivery fails; asset stays deployed
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "delivered"},
            headers=ngo1_headers,
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/v1/claims/{claim_id}/status",
            json={"status": "rejected"},
            headers=admin_headers,
        ).status_code
        == 409
    )
    assert (
        client.get("/api/v1/assets/ast-004", headers=admin_headers).json()["status"]
        == "deployed"
    )

    # No other NGO can claim the deployed asset
    assert (
        client.post(
            "/api/v1/claims",
            json={
                "asset_id": "ast-004",
                "beneficiary_id": ngo2_ben_id,
                "purpose_summary": "Cannot claim a deployed asset.",
            },
            headers=ngo2_headers,
        ).status_code
        == 409
    )


def test_rejection_releases_reserved_asset_for_reclaim_and_blocks_stale_rejection() -> None:
    admin_headers = _login_header("admin@udaanbank.org")
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    ngo2_headers, ngo2_id, ngo2_ben_id = _create_active_ngo_with_beneficiary(
        "reject.ngo2@udaan.org", "Rejection Test NGO", "Geeta Patel"
    )

    # 1. NGO1 claims ast-004 -> asset becomes reserved
    claim1 = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": "ben-001",
            "purpose_summary": "Initial claim subject to rejection.",
        },
        headers=ngo1_headers,
    )
    assert claim1.status_code == 201
    claim1_id = claim1.json()["claim_id"]
    assert (
        client.get("/api/v1/assets/ast-004", headers=admin_headers).json()["status"]
        == "reserved"
    )

    # 2. Admin rejects claim1 -> asset returns to available and active_claim_id clears
    reject = client.patch(
        f"/api/v1/claims/{claim1_id}/status",
        json={"status": "rejected"},
        headers=admin_headers,
    )
    assert reject.status_code == 200
    assert reject.json()["status"] == "rejected"

    asset_released = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_released["status"] == "available"
    assert asset_released["active_claim_id"] is None

    # Repeated rejection fails
    assert (
        client.patch(
            f"/api/v1/claims/{claim1_id}/status",
            json={"status": "rejected"},
            headers=admin_headers,
        ).status_code
        == 409
    )

    # 3. NGO2 can now claim ast-004
    claim2 = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": ngo2_ben_id,
            "purpose_summary": "Reclaiming released asset for Pragati dairy group.",
        },
        headers=ngo2_headers,
    )
    assert claim2.status_code == 201
    claim2_id = claim2.json()["claim_id"]
    assert claim2.json()["ngo_id"] == ngo2_id

    asset_reclaimed = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_reclaimed["status"] == "reserved"
    assert asset_reclaimed["active_claim_id"] == claim2_id

    # Stale/corrupted pending claim pointing at ast-004 cannot release NGO2's reservation
    with mock_store.lock:
        mock_store.get_table("udaan_claims")["clm-stale"] = {
            "claim_id": "clm-stale",
            "asset_id": "ast-004",
            "ngo_id": "usr-ngo-01",
            "beneficiary_id": "ben-001",
            "status": "pending_review",
            "purpose_summary": "Stale claim.",
            "requested_at": "2026-12-01T00:00:00Z",
            "updated_at": "2026-12-01T00:00:00Z",
        }

    stale_reject = client.patch(
        "/api/v1/claims/clm-stale/status",
        json={"status": "rejected"},
        headers=admin_headers,
    )
    assert stale_reject.status_code == 409
    asset_after_stale = client.get("/api/v1/assets/ast-004", headers=admin_headers).json()
    assert asset_after_stale["status"] == "reserved"
    assert asset_after_stale["active_claim_id"] == claim2_id


def test_failed_mock_transition_leaves_all_records_unchanged() -> None:
    admin_headers = _login_header("admin@udaanbank.org")

    # Simulate missing beneficiary when approving clm-003 -> must fail cleanly with no partial update
    with mock_store.lock:
        del mock_store.get_table("udaan_beneficiaries")["ben-001"]

    resp = client.patch(
        "/api/v1/claims/clm-003/status",
        json={"status": "approved"},
        headers=admin_headers,
    )
    assert resp.status_code == 404

    # Both claim and asset must remain completely unchanged
    claim = client.get("/api/v1/claims/clm-003", headers=admin_headers).json()
    asset = client.get("/api/v1/assets/ast-001", headers=admin_headers).json()
    assert claim["status"] == "pending_review"
    assert asset["status"] == "reserved"
    assert asset["active_claim_id"] == "clm-003"


# ---------------------------------------------------------------------------
# 5. Mocked boto3 DynamoDB Transaction Tests
# ---------------------------------------------------------------------------
def _make_dynamodb_service() -> DomainService:
    aws_settings = Settings(data_source="dynamodb", aws_region="ap-south-1")
    repos = get_repositories(aws_settings)
    return DomainService(repos, StorageService(aws_settings))


def _mock_dynamodb_tables(
    users_item=None,
    asset_item=None,
    beneficiary_item=None,
    claim_item=None,
    transact_side_effect=None,
):
    mock_client = MagicMock()
    if transact_side_effect is not None:
        mock_client.transact_write_items.side_effect = transact_side_effect
    else:
        mock_client.transact_write_items.return_value = {}

    tables = {}
    for name, item in [
        ("udaan_users", users_item),
        ("udaan_assets", asset_item),
        ("udaan_beneficiaries", beneficiary_item),
        ("udaan_claims", claim_item),
    ]:
        tbl = MagicMock()
        tbl.get_item.return_value = {"Item": item} if item else {}
        tables[name] = tbl

    mock_resource = MagicMock()
    mock_resource.meta.client = mock_client
    mock_resource.Table.side_effect = lambda name: tables[name]
    return mock_resource, mock_client


def test_dynamodb_create_claim_builds_atomic_transact_write_items() -> None:
    service = _make_dynamodb_service()
    asset = {"asset_id": "ast-004", "donor_id": "usr-donor-02", "status": "available"}
    beneficiary = {"beneficiary_id": "ben-001", "ngo_id": "usr-ngo-01"}
    mock_resource, mock_client = _mock_dynamodb_tables(
        asset_item=asset, beneficiary_item=beneficiary
    )

    from app.schemas.claim import ClaimCreate

    payload = ClaimCreate(
        asset_id="ast-004",
        beneficiary_id="ben-001",
        purpose_summary="Atomic DynamoDB test claim.",
    )
    current_user = {"user_id": "usr-ngo-01", "role": "ngo", "status": "active"}

    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_resource):
        created = service.create_claim(payload, current_user)

    assert created["status"] == "pending_review"
    assert created["ngo_id"] == "usr-ngo-01"
    mock_client.transact_write_items.assert_called_once()

    transact_items = mock_client.transact_write_items.call_args.kwargs["TransactItems"]
    assert len(transact_items) == 2

    asset_update = transact_items[0]["Update"]
    assert asset_update["TableName"] == "udaan_assets"
    assert asset_update["Key"] == {"asset_id": {"S": "ast-004"}}
    assert "attribute_exists(asset_id)" in asset_update["ConditionExpression"]
    assert "#status = :available" in asset_update["ConditionExpression"]
    assert asset_update["ExpressionAttributeValues"][":reserved"] == {"S": "reserved"}
    assert asset_update["ExpressionAttributeValues"][":available"] == {"S": "available"}
    assert asset_update["ExpressionAttributeValues"][":claim_id"] == {
        "S": created["claim_id"]
    }

    claim_put = transact_items[1]["Put"]
    assert claim_put["TableName"] == "udaan_claims"
    assert claim_put["ConditionExpression"] == "attribute_not_exists(claim_id)"
    assert claim_put["Item"]["claim_id"] == {"S": created["claim_id"]}
    assert claim_put["Item"]["status"] == {"S": "pending_review"}


def test_dynamodb_transaction_canceled_conditional_check_maps_to_409_conflict() -> None:
    service = _make_dynamodb_service()
    asset = {"asset_id": "ast-004", "donor_id": "usr-donor-02", "status": "available"}
    beneficiary = {"beneficiary_id": "ben-001", "ngo_id": "usr-ngo-01"}

    cancel_exc = ClientError(
        {
            "Error": {"Code": "TransactionCanceledException", "Message": "Internal AWS details"},
            "CancellationReasons": [
                {"Code": "ConditionalCheckFailed", "Message": "The conditional request failed"},
                {"Code": "None"},
            ],
        },
        "TransactWriteItems",
    )
    mock_resource, _ = _mock_dynamodb_tables(
        asset_item=asset,
        beneficiary_item=beneficiary,
        transact_side_effect=cancel_exc,
    )

    from app.core.exceptions import ConflictError
    from app.schemas.claim import ClaimCreate

    payload = ClaimCreate(
        asset_id="ast-004",
        beneficiary_id="ben-001",
        purpose_summary="Concurrent DynamoDB conflict test.",
    )
    current_user = {"user_id": "usr-ngo-01", "role": "ngo", "status": "active"}

    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_resource):
        try:
            service.create_claim(payload, current_user)
            raise AssertionError("Expected ConflictError")
        except ConflictError as exc:
            assert exc.status_code == 409
            assert exc.message == "This asset is no longer available for claiming."
            assert "Internal AWS" not in exc.message


def test_dynamodb_outage_or_non_condition_error_maps_to_503_database_error() -> None:
    service = _make_dynamodb_service()
    asset = {"asset_id": "ast-004", "donor_id": "usr-donor-02", "status": "available"}
    beneficiary = {"beneficiary_id": "ben-001", "ngo_id": "usr-ngo-01"}

    from app.core.exceptions import DatabaseError
    from app.schemas.claim import ClaimCreate

    payload = ClaimCreate(
        asset_id="ast-004",
        beneficiary_id="ben-001",
        purpose_summary="DynamoDB outage test.",
    )
    current_user = {"user_id": "usr-ngo-01", "role": "ngo", "status": "active"}

    for side_effect in [
        ClientError(
            {"Error": {"Code": "InternalServerError", "Message": "Service outage"}},
            "TransactWriteItems",
        ),
        ClientError(
            {
                "Error": {"Code": "TransactionCanceledException", "Message": "Throttled"},
                "CancellationReasons": [
                    {"Code": "ProvisionedThroughputExceeded"},
                    {"Code": "None"},
                ],
            },
            "TransactWriteItems",
        ),
        BotoCoreError(),
    ]:
        mock_resource, _ = _mock_dynamodb_tables(
            asset_item=asset,
            beneficiary_item=beneficiary,
            transact_side_effect=side_effect,
        )
        with patch(
            "app.repositories.base.get_dynamodb_resource", return_value=mock_resource
        ):
            try:
                service.create_claim(payload, current_user)
                raise AssertionError("Expected DatabaseError")
            except DatabaseError as exc:
                assert exc.status_code == 503


def test_dynamodb_lifecycle_transitions_build_exact_transact_items() -> None:
    service = _make_dynamodb_service()
    admin_user = {"user_id": "usr-admin-01", "role": "admin", "status": "active"}

    # Approve: updates claim, asset (requires reserved + active_claim_id), beneficiary
    claim_pending = {
        "claim_id": "clm-900",
        "asset_id": "ast-900",
        "ngo_id": "usr-ngo-01",
        "beneficiary_id": "ben-900",
        "status": "pending_review",
    }
    mock_res, mock_client = _mock_dynamodb_tables(claim_item=claim_pending)
    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_res):
        approved = service.update_claim_status("clm-900", "approved", admin_user)
    assert approved["status"] == "approved"
    approve_items = mock_client.transact_write_items.call_args.kwargs["TransactItems"]
    assert len(approve_items) == 3
    assert "#status = :reserved AND #active_claim_id = :claim_id" in (
        approve_items[1]["Update"]["ConditionExpression"]
    )

    # In transit: updates claim + ConditionCheck on asset
    claim_approved = {**claim_pending, "status": "approved"}
    mock_res, mock_client = _mock_dynamodb_tables(claim_item=claim_approved)
    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_res):
        in_transit = service.update_claim_status("clm-900", "in_transit", admin_user)
    assert in_transit["status"] == "in_transit"
    transit_items = mock_client.transact_write_items.call_args.kwargs["TransactItems"]
    assert len(transit_items) == 2
    assert "ConditionCheck" in transit_items[1]
    assert transit_items[1]["ConditionCheck"]["ExpressionAttributeValues"][":claimed"] == {
        "S": "claimed"
    }

    # Delivered: updates claim, asset (deployed + REMOVE active_claim_id), beneficiary (active)
    claim_transit = {**claim_pending, "status": "in_transit"}
    mock_res, mock_client = _mock_dynamodb_tables(claim_item=claim_transit)
    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_res):
        delivered = service.update_claim_status("clm-900", "delivered", admin_user)
    assert delivered["status"] == "delivered"
    deliver_items = mock_client.transact_write_items.call_args.kwargs["TransactItems"]
    assert "REMOVE #active_claim_id" in deliver_items[1]["Update"]["UpdateExpression"]

    # Rejected: updates claim, asset (available + REMOVE active_claim_id)
    mock_res, mock_client = _mock_dynamodb_tables(claim_item=claim_pending)
    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_res):
        rejected = service.update_claim_status("clm-900", "rejected", admin_user)
    assert rejected["status"] == "rejected"
    reject_items = mock_client.transact_write_items.call_args.kwargs["TransactItems"]
    assert len(reject_items) == 2
    assert "REMOVE #active_claim_id" in reject_items[1]["Update"]["UpdateExpression"]
    assert "#status = :reserved AND #active_claim_id = :claim_id" in (
        reject_items[1]["Update"]["ConditionExpression"]
    )


# ---------------------------------------------------------------------------
# 6. Stage 3 Migration / Reconciliation Planner Test
# ---------------------------------------------------------------------------
def test_stage3_reconciliation_planner_identifies_legacy_mismatches_and_conflicts() -> None:
    assets = [
        {"asset_id": "ast-1", "status": "available"},
        {"asset_id": "ast-2", "status": "claimed", "active_claim_id": "clm-2"},
        {"asset_id": "ast-3", "status": "deployed", "active_claim_id": "clm-old"},
        {"asset_id": "ast-4", "status": "available"},
    ]
    claims = [
        {"claim_id": "clm-1", "asset_id": "ast-1", "status": "pending_review"},
        {"claim_id": "clm-2", "asset_id": "ast-2", "status": "approved"},
        {"claim_id": "clm-3", "asset_id": "ast-3", "status": "delivered"},
        {"claim_id": "clm-4a", "asset_id": "ast-4", "status": "pending_review"},
        {"claim_id": "clm-4b", "asset_id": "ast-4", "status": "approved"},
    ]

    actions, conflicts = plan_reconciliation(assets, claims)
    assert len(conflicts) == 1
    assert "ast-4" in conflicts[0]
    assert len(actions) == 2
    by_asset = {a["asset_id"]: a for a in actions}
    assert by_asset["ast-1"]["target_status"] == "reserved"
    assert by_asset["ast-1"]["target_active_claim_id"] == "clm-1"
    assert by_asset["ast-3"]["target_active_claim_id"] is None


# ---------------------------------------------------------------------------
# 7. LocalStack Endpoint & Winter Relief Category Integration Tests
# ---------------------------------------------------------------------------
def test_localstack_s3_and_dynamodb_client_configuration() -> None:
    ls_settings = Settings(
        data_source="dynamodb",
        aws_region="ap-south-1",
        dynamodb_endpoint_url="http://localhost:4566",
        s3_endpoint_url="http://localhost:4566",
        s3_bucket_name="udaan-winter-media-local",
    )
    assert ls_settings.is_localstack is True

    mock_s3 = MagicMock()
    with patch("app.services.storage_service.boto3.client", return_value=mock_s3) as m_client:
        StorageService(ls_settings)._s3_client()
        kwargs = m_client.call_args.kwargs
        assert kwargs["endpoint_url"] == "http://localhost:4566"
        assert kwargs["config"].s3 == {"addressing_style": "path"}

    from app.db.dynamodb import get_dynamodb_resource

    with patch("app.db.dynamodb.boto3.resource") as m_res:
        get_dynamodb_resource(ls_settings)
        res_kwargs = m_res.call_args.kwargs
        assert res_kwargs["endpoint_url"] == "http://localhost:4566"


def test_winter_relief_blanket_run_competing_ngos() -> None:
    ngo1_headers = _login_header("ananya@sakshamlivelihoods.org")
    ngo2_headers = _login_header("rohan@himachalwinter.org")

    # NGO 1 reserves seeded winter blankets bundle (ast-005) for Kashmiri Gate Night Shelter (ben-004)
    win = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-005",
            "beneficiary_id": "ben-004",
            "purpose_summary": "Cold-wave thermal blankets dispatch for Kashmiri Gate shelter.",
        },
        headers=ngo1_headers,
    )
    assert win.status_code == 201
    assert win.json()["status"] == "pending_review"

    # NGO 2 attempts to claim the same winter blanket bundle for Shimla Shelter -> 409 Conflict
    lose = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-005",
            "beneficiary_id": "ben-005",
            "purpose_summary": "Competing winter shelter request for Shimla.",
        },
        headers=ngo2_headers,
    )
    assert lose.status_code == 409

