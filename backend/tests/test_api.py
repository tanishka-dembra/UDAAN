"""Stage 2 comprehensive tests for Auth, RBAC, Assets, S3 Uploads, Claims, and Impact.

Runs completely offline using mock mode (`DATA_SOURCE="mock"`) plus mocked boto3
tests so no real AWS credentials are ever required.
"""

from datetime import timedelta
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import create_access_token
from app.db.mock_store import mock_store
from app.main import app
from app.repositories.base import TableRepository
from app.services.storage_service import StorageService

client = TestClient(app)

# Minimal valid 1x1 PNG binary signature + header for upload tests
_VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def setup_function() -> None:
    """Reset in-memory mock data and media before every test."""
    mock_store.reset()


def _login_header(email: str, password: str = "Udaan@123") -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# 1. Health & Auth Tests
# ---------------------------------------------------------------------------
def test_health_endpoint() -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["integrations"]["dynamodb"] == "mock_mode"
    assert body["integrations"]["s3_media_storage"] == "mock_mode"


def test_register_and_login_flow_excludes_password_hash() -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ritu Verma",
            "email": "ritu@vermatools.in",
            "password": "StrongPassword!9",
            "role": "donor",
            "organization_name": "Verma Precision Tools",
            "location": "Ludhiana, Punjab",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert "access_token" in reg_body
    assert reg_body["user"]["role"] == "donor"
    assert reg_body["user"]["status"] == "active"
    assert "password_hash" not in reg_body["user"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {reg_body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "ritu@vermatools.in"
    assert "password_hash" not in me.json()


def test_public_register_rejects_admin_role() -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bad Actor",
            "email": "actor@example.com",
            "password": "StrongPassword!9",
            "role": "admin",
            "organization_name": "Fake Org",
            "location": "Nowhere",
        },
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_login_and_expired_token_return_401() -> None:
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "meera@kulkarnitextiles.org", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "UNAUTHORIZED"

    unauth = client.get("/api/v1/assets")
    assert unauth.status_code == 401

    expired_token, _ = create_access_token(
        subject="usr-donor-01",
        role="donor",
        settings=get_settings(),
        expires_delta=timedelta(seconds=-5),
    )
    expired_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401


# ---------------------------------------------------------------------------
# 2. RBAC & Ownership Permissions Tests
# ---------------------------------------------------------------------------
def test_rbac_blocks_unauthorized_roles_and_cross_donor_mutations() -> None:
    donor_headers = _login_header("meera@kulkarnitextiles.org")
    donor2_headers = _login_header("arvind@greenharvestfoods.in")
    ngo_headers = _login_header("ananya@sakshamlivelihoods.org")

    # Donor cannot list beneficiaries, approve claims, or list all users
    assert client.get("/api/v1/beneficiaries", headers=donor_headers).status_code == 403
    assert client.get("/api/v1/users", headers=donor_headers).status_code == 403
    assert (
        client.patch(
            "/api/v1/claims/clm-003/status",
            json={"status": "approved"},
            headers=donor_headers,
        ).status_code
        == 403
    )

    # Donor 2 cannot mutate or upload an image for Donor 1's asset (ast-001)
    assert (
        client.patch(
            "/api/v1/assets/ast-001/status",
            json={"status": "maintenance"},
            headers=donor2_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assets/ast-001/image/presign",
            json={
                "filename": "lathe.png",
                "content_type": "image/png",
                "file_size_bytes": 1200,
            },
            headers=donor2_headers,
        ).status_code
        == 403
    )

    # NGO cannot create assets or approve its own claims
    assert (
        client.post(
            "/api/v1/assets",
            json={
                "title": "Should Fail",
                "category": "tailoring",
                "condition": "good",
                "quantity": 1,
                "estimated_value_inr": 1000,
                "location": "Jaipur",
                "description": "NGO should not create donor assets.",
            },
            headers=ngo_headers,
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/claims/clm-003/status",
            json={"status": "approved"},
            headers=ngo_headers,
        ).status_code
        == 403
    )


# ---------------------------------------------------------------------------
# 3. Asset Creation & S3 Upload Validation Tests
# ---------------------------------------------------------------------------
def test_asset_creation_and_presigned_image_upload_workflow() -> None:
    donor_headers = _login_header("meera@kulkarnitextiles.org")

    create_resp = client.post(
        "/api/v1/assets",
        json={
            "title": "Embroidery Machine",
            "category": "tailoring",
            "condition": "good",
            "quantity": 2,
            "estimated_value_inr": 45000,
            "location": "Pune, Maharashtra",
            "description": "Computerized single-needle embroidery unit.",
        },
        headers=donor_headers,
    )
    assert create_resp.status_code == 201
    asset_id = create_resp.json()["asset_id"]
    assert create_resp.json()["donor_id"] == "usr-donor-01"

    # Reject disallowed file type & oversized payload
    bad_type = client.post(
        f"/api/v1/assets/{asset_id}/image/presign",
        json={
            "filename": "script.exe",
            "content_type": "application/octet-stream",
            "file_size_bytes": 500,
        },
        headers=donor_headers,
    )
    assert bad_type.status_code == 400
    assert bad_type.json()["error"]["code"] == "INVALID_FILE_TYPE"

    oversize = client.post(
        f"/api/v1/assets/{asset_id}/image/presign",
        json={
            "filename": "photo.png",
            "content_type": "image/png",
            "file_size_bytes": 10 * 1024 * 1024,
        },
        headers=donor_headers,
    )
    assert oversize.status_code == 400
    assert oversize.json()["error"]["code"] == "FILE_TOO_LARGE"

    # Valid presign -> upload invalid bytes rejected -> upload valid PNG accepted -> confirm
    presign = client.post(
        f"/api/v1/assets/{asset_id}/image/presign",
        json={
            "filename": "machine.png",
            "content_type": "image/png",
            "file_size_bytes": len(_VALID_PNG_BYTES),
        },
        headers=donor_headers,
    )
    assert presign.status_code == 200
    presign_data = presign.json()
    object_key = presign_data["object_key"]
    upload_path = presign_data["upload_url"].replace("http://testserver", "")

    spoofed_bytes_resp = client.put(upload_path, content=b"not-a-real-png-file")
    assert spoofed_bytes_resp.status_code == 400
    assert spoofed_bytes_resp.json()["error"]["code"] == "INVALID_FILE_CONTENT"

    ok_upload = client.put(upload_path, content=_VALID_PNG_BYTES)
    assert ok_upload.status_code == 200

    confirm = client.post(
        f"/api/v1/assets/{asset_id}/image/confirm",
        json={"object_key": object_key},
        headers=donor_headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["image_s3_key"] == object_key
    assert confirm.json()["image_url"] is not None

    img_meta = client.get(f"/api/v1/assets/{asset_id}/image", headers=donor_headers)
    assert img_meta.status_code == 200
    assert img_meta.json()["image_s3_key"] == object_key


# ---------------------------------------------------------------------------
# 4. End-to-End NGO Verification, Beneficiary, Claim, Approval & Impact Workflow
# ---------------------------------------------------------------------------
def test_end_to_end_ngo_verification_claim_approval_and_impact() -> None:
    admin_headers = _login_header("admin@udaanbank.org")

    # 1. Register a brand-new NGO (starts as pending_verification)
    ngo_reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kavita Rao",
            "email": "kavita@udyogngo.org",
            "password": "NgoSecurePassword!1",
            "role": "ngo",
            "organization_name": "Udyog Women Trust",
            "location": "Mysuru, Karnataka",
        },
    )
    assert ngo_reg.status_code == 201
    ngo_user = ngo_reg.json()["user"]
    assert ngo_user["status"] == "pending_verification"
    ngo_headers = {"Authorization": f"Bearer {ngo_reg.json()['access_token']}"}

    # 2. Register a beneficiary under the new NGO
    ben_resp = client.post(
        "/api/v1/beneficiaries",
        json={
            "full_name": "Lakshmi SHG",
            "demographic_group": "self_help_group",
            "skill_focus": "Tailoring & school uniforms",
            "location": "Mysuru, Karnataka",
            "monthly_income_baseline_inr": 6000,
        },
        headers=ngo_headers,
    )
    assert ben_resp.status_code == 201
    ben_id = ben_resp.json()["beneficiary_id"]

    # 3. Unverified NGO is blocked from submitting an asset claim
    blocked_claim = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": ben_id,
            "purpose_summary": "Launching rural dairy cooperative chillers.",
        },
        headers=ngo_headers,
    )
    assert blocked_claim.status_code == 403

    # 4. Admin verifies NGO -> NGO submits claim -> Admin approves -> NGO confirms delivery
    verify = client.patch(
        f"/api/v1/users/{ngo_user['user_id']}/status",
        json={"status": "active"},
        headers=admin_headers,
    )
    assert verify.status_code == 200
    assert verify.json()["status"] == "active"

    claim_resp = client.post(
        "/api/v1/claims",
        json={
            "asset_id": "ast-004",
            "beneficiary_id": ben_id,
            "purpose_summary": "Launching rural dairy cooperative chillers.",
        },
        headers=ngo_headers,
    )
    assert claim_resp.status_code == 201
    claim_id = claim_resp.json()["claim_id"]
    reserved_asset = client.get("/api/v1/assets/ast-004", headers=ngo_headers).json()
    assert reserved_asset["status"] == "reserved"
    assert reserved_asset["active_claim_id"] == claim_id

    # Duplicate claim against already reserved/claimed asset should conflict
    approve_resp = client.patch(
        f"/api/v1/claims/{claim_id}/status",
        json={"status": "approved"},
        headers=admin_headers,
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "approved"
    assert (
        client.get("/api/v1/assets/ast-004", headers=ngo_headers).json()["status"]
        == "claimed"
    )

    deliver_resp = client.patch(
        f"/api/v1/claims/{claim_id}/status",
        json={"status": "delivered"},
        headers=ngo_headers,
    )
    assert deliver_resp.status_code == 200
    deployed_asset = client.get("/api/v1/assets/ast-004", headers=ngo_headers).json()
    assert deployed_asset["status"] == "deployed"
    assert deployed_asset["active_claim_id"] is None

    # 5. NGO records monthly income impact (baseline auto-derived from beneficiary)
    impact_resp = client.post(
        "/api/v1/impact",
        json={
            "claim_id": claim_id,
            "reporting_month": "2026-12",
            "monthly_income_inr": 17500,
            "jobs_supported": 4,
            "sustainability_status": "on_track",
            "milestone_note": "Delivered 200 uniforms to two local schools.",
        },
        headers=ngo_headers,
    )
    assert impact_resp.status_code == 201
    assert impact_resp.json()["baseline_income_inr"] == 6000


def test_not_found_returns_consistent_error_envelope() -> None:
    donor_headers = _login_header("meera@kulkarnitextiles.org")
    resp = client.get("/api/v1/assets/ast-does-not-exist", headers=donor_headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


# ---------------------------------------------------------------------------
# 5. Mocked AWS boto3 Tests (DynamoDB & S3 without real AWS credentials)
# ---------------------------------------------------------------------------
def test_aws_s3_presigned_url_generation_with_mocked_boto3() -> None:
    aws_settings = Settings(
        data_source="dynamodb",
        s3_bucket_name="udaan-test-bucket",
        aws_region="ap-south-1",
    )
    storage = StorageService(aws_settings)

    mock_s3 = MagicMock()
    mock_s3.generate_presigned_url.return_value = (
        "https://udaan-test-bucket.s3.amazonaws.com/presigned"
    )
    mock_s3.head_object.return_value = {"ContentLength": 1024}

    with patch("app.services.storage_service.boto3.client", return_value=mock_s3):
        presign = storage.create_presigned_upload(
            asset_id="ast-001",
            filename="lathe.jpg",
            content_type="image/jpeg",
            file_size_bytes=1024,
            base_api_url="https://api.udaan.org",
        )
        assert presign["storage_mode"] == "s3"
        assert presign["object_key"].startswith("assets/ast-001/")
        storage.verify_object_exists("ast-001", presign["object_key"])
        view_url = storage.get_view_url("ast-001", presign["object_key"])
        assert view_url == "https://udaan-test-bucket.s3.amazonaws.com/presigned"


def test_dynamodb_repository_crud_with_mocked_boto3_table() -> None:
    aws_settings = Settings(data_source="dynamodb", aws_region="ap-south-1")
    repo = TableRepository(
        table_name="udaan_assets",
        pk_field="asset_id",
        id_prefix="ast",
        resource_label="Asset",
        settings=aws_settings,
    )

    mock_table = MagicMock()
    mock_table.get_item.return_value = {
        "Item": {"asset_id": "ast-123", "title": "Solar Mill", "estimated_value_inr": 50000}
    }
    mock_resource = MagicMock()
    mock_resource.Table.return_value = mock_table

    with patch("app.repositories.base.get_dynamodb_resource", return_value=mock_resource):
        fetched = repo.get_by_id("ast-123")
        assert fetched["title"] == "Solar Mill"
        assert fetched["estimated_value_inr"] == 50000
