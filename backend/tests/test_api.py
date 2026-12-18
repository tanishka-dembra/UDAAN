"""Stage 1 smoke tests for the UDAAN FastAPI backend."""

from fastapi.testclient import TestClient

from app.db.mock_store import mock_store
from app.main import app

client = TestClient(app)


def setup_function() -> None:
    """Ensure every test starts with clean Stage 1 mock seed data."""
    mock_store.reset()


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["data_source"] == "mock"


def test_dashboard_summary_endpoint() -> None:
    response = client.get("/api/v1/dashboard/summary?role=admin")
    assert response.status_code == 200
    body = response.json()
    assert body["metrics"]["total_assets"] == 4
    assert body["metrics"]["total_claims"] == 3


def test_create_and_fetch_asset() -> None:
    create_resp = client.post(
        "/api/v1/assets",
        json={
            "donor_id": "usr-donor-01",
            "title": "Embroidery Machine",
            "category": "tailoring",
            "condition": "good",
            "quantity": 2,
            "estimated_value_inr": 45000,
            "location": "Pune, Maharashtra",
            "description": "Computerized single-needle embroidery unit.",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["status"] == "available"

    get_resp = client.get(f"/api/v1/assets/{created['asset_id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Embroidery Machine"


def test_not_found_returns_consistent_error_envelope() -> None:
    response = client.get("/api/v1/assets/ast-does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"

