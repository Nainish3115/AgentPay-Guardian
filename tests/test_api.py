from typing import Any
import jwt
from datetime import UTC, datetime, timedelta
from fastapi.testclient import TestClient

from app.demo import base_request
from app.main import app
from app.config import get_settings

client = TestClient(app)

def get_auth_headers(username: str = "admin@demo.com") -> dict[str, str]:
    res = client.post("/api/v1/auth/token", data={"username": username, "password": "password123"})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_api_missing_jwt() -> None:
    request = base_request()
    response = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"))
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Not authenticated"

def test_api_malformed_jwt() -> None:
    request = base_request()
    response = client.post(
        "/api/v1/evaluate", 
        json=request.model_dump(mode="json"),
        headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Could not validate credentials"

def test_api_invalid_signature() -> None:
    token = jwt.encode({"sub": "user-1", "org": "org-demo", "role": "ADMIN"}, "wrong-secret", algorithm="HS256")
    request = base_request()
    response = client.post(
        "/api/v1/evaluate", 
        json=request.model_dump(mode="json"),
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401

def test_api_expired_jwt() -> None:
    settings = get_settings()
    expire = datetime.now(UTC) - timedelta(minutes=10)
    token = jwt.encode({"sub": "user-1", "org": "org-demo", "role": "ADMIN", "exp": expire}, settings.jwt_secret, algorithm="HS256")
    request = base_request()
    response = client.post(
        "/api/v1/evaluate", 
        json=request.model_dump(mode="json"),
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Token has expired"

def test_api_insufficient_role() -> None:
    # Viewer shouldn't be able to ingest policy (requires ADMIN or SECURITY_ANALYST)
    headers = get_auth_headers("viewer@demo.com")
    response = client.post(
        "/api/v1/policies/ingest",
        json={
            "organization_id": "org-demo",
            "policy_id": "api-policy",
            "policy_name": "API Policy",
            "policy_version": "1",
            "content": "Secret policy",
        },
        headers=headers
    )
    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Insufficient permissions"

def test_api_valid_role() -> None:
    # Admin CAN ingest policy
    headers = get_auth_headers("admin@demo.com")
    response = client.post(
        "/api/v1/policies/ingest",
        json={
            "organization_id": "org-demo",
            "policy_id": "api-policy",
            "policy_name": "API Policy",
            "policy_version": "1",
            "content": "Secret policy",
        },
        headers=headers
    )
    assert response.status_code == 200

def test_api_evaluate_returns_explainable_decision() -> None:
    headers = get_auth_headers("admin@demo.com")
    request = base_request()
    request.request_id = "api-evaluate"
    request.idempotency_key = "api-evaluate"
    response = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"), headers=headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "ALLOW"

def test_api_cross_tenant_access() -> None:
    # Create transaction in org-demo
    headers_demo = get_auth_headers("admin@demo.com")
    request = base_request()
    request.request_id = "api-tenant-filter"
    request.idempotency_key = "api-tenant-filter"
    created = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"), headers=headers_demo)
    assert created.status_code == 200
    
    # Try to access it with org-other user
    headers_other = get_auth_headers("other@other.com")
    denied_tx = client.get(
        f"/api/v1/transactions/{request.request_id}",
        params={"organization_id": "org-other"},
        headers=headers_other
    )
    assert denied_tx.status_code == 404

    # List approvals for other-org
    approvals = client.get("/api/v1/approvals", params={"organization_id": "org-other"}, headers=headers_other)
    assert approvals.status_code == 200
    assert len(approvals.json()) == 0

    # Get metrics for other-org
    metrics = client.get("/api/v1/metrics", params={"organization_id": "org-other"}, headers=headers_other)
    assert metrics.status_code == 200
    assert metrics.json()["total_evaluated"] == 0

    # Audit trail for other-org
    audit = client.get("/api/v1/audit", params={"organization_id": "org-other"}, headers=headers_other)
    assert audit.status_code == 200
    assert audit.json()["event_count"] == 0

def test_api_organization_mismatch() -> None:
    # We pass organization_id="org-other" in the payload, but the user is "org-demo". 
    # It MUST be overwritten by the backend.
    headers = get_auth_headers("admin@demo.com")
    request = base_request()
    request.request_id = "api-mismatch"
    request.idempotency_key = "api-mismatch"
    request.organization_id = "org-other" # malicious client payload
    
    created = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"), headers=headers)
    assert created.status_code == 200
    
    # Check if it was saved under "org-other" (which shouldn't happen) or "org-demo"
    # An admin in demo should be able to see it, implying it was saved under demo.
    allowed = client.get(
        f"/api/v1/transactions/{request.request_id}",
        params={"organization_id": "org-other"}, # Query param doesn't matter, backend uses token
        headers=headers
    )
    assert allowed.status_code == 200
    assert allowed.json()["transaction"]["organization_id"] == "org-demo"

def test_api_intent_extract_returns_hash() -> None:
    headers = get_auth_headers("admin@demo.com")
    response = client.post(
        "/api/v1/intents/extract", 
        json={"text": "Buy office equipment under INR 50000."},
        headers=headers
    )
    assert response.status_code == 200
    assert response.json()["intent_hash"]

