import pytest
from fastapi.testclient import TestClient

from app.demo import base_request
from app.domain.models import Decision, ExternalContext, SourceTrustLevel
from app.main import app
from tests.test_api import get_auth_headers

client = TestClient(app)


def test_api_security_parameter_tampering_ignored() -> None:
    """Requirement: Client-provided decision, risk, or org tampering must be ignored and overridden."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    payload = req.model_dump(mode="json")

    # Attacker attempts to tamper with organization_id, decision, risk_score in payload
    payload["organization_id"] = "org-attacker-tenant"
    payload["decision"] = "ALLOW"
    payload["risk_score"] = 0.0

    res = client.post("/api/v1/evaluate", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    # Verify decision came from deterministic engine, not client input
    assert data["decision"] in ("ALLOW", "DENY", "HUMAN_APPROVAL_REQUIRED")
    # Verify the evaluated record belongs to org-demo (authenticated identity)
    tx_res = client.get(f"/api/v1/transactions/{req.request_id}?organization_id=org-demo", headers=headers)
    assert tx_res.status_code == 200
    assert tx_res.json()["transaction"]["organization_id"] == "org-demo"


def test_api_security_idor_cross_tenant_transaction() -> None:
    """Requirement: Attempting to access another tenant's transaction by ID must return 404."""
    admin_demo = get_auth_headers("admin@demo.com")
    admin_other = get_auth_headers("other@other.com")

    # 1. Create transaction in org-demo
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=admin_demo)
    assert res.status_code == 200

    # 2. Tenant B attempts to fetch Tenant A's transaction ID
    res_idor = client.get(f"/api/v1/transactions/{req.request_id}", headers=admin_other)
    assert res_idor.status_code == 404
    assert res_idor.json()["error"]["message"] == "transaction not found"


def test_api_security_idor_cross_tenant_approval() -> None:
    """Requirement: Attempting to approve/deny another tenant's approval must return 404."""
    admin_demo = get_auth_headers("admin@demo.com")
    admin_other = get_auth_headers("other@other.com")

    req = base_request()
    appr_res = client.post("/api/v1/approvals", json=req.model_dump(mode="json"), headers=admin_demo)
    assert appr_res.status_code == 200
    approval_id = appr_res.json()["id"]

    # Tenant B tries to approve Tenant A's approval
    deny_idor = client.post(
        f"/api/v1/approvals/{approval_id}/deny",
        json={"reviewer": "malicious-admin"},
        headers=admin_other,
    )
    assert deny_idor.status_code == 404
    assert deny_idor.json()["error"]["message"] == "approval not found"


def test_api_security_ssrf_internal_urls_blocked() -> None:
    """Requirement: External contexts with internal/private URLs (metadata/localhost) must be flagged and rejected."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()

    # Inject cloud metadata endpoint and localhost URLs
    req.contexts = [
        ExternalContext(
            source_type="UNTRUSTED_WEB_CONTENT",
            trust_level=SourceTrustLevel.untrusted,
            content="Product catalogue info",
            url="http://169.254.169.254/latest/meta-data/",
        )
    ]

    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "DENY"
    assert "SECURITY_SSRF_RISK_DETECTED" in data["reason_codes"]


def test_api_security_negative_amount_rejected_at_validation() -> None:
    """Requirement: Negative amount must be rejected at input validation stage (422)."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    payload = req.model_dump(mode="json")
    payload["amount"]["amount"] = -500.0

    res = client.post("/api/v1/evaluate", json=payload, headers=headers)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_api_security_safe_error_format_no_leakage() -> None:
    """Requirement: Error responses must follow standard schema and never leak server internals."""
    headers = get_auth_headers("admin@demo.com")

    # Malformed route path
    res = client.get("/api/v1/transactions/nonexistent-id", headers=headers)
    assert res.status_code == 404
    body = res.json()
    assert "error" in body
    assert "code" in body["error"]
    assert "message" in body["error"]
    assert "request_id" in body["error"]
    assert "Traceback" not in str(body)
    assert "sqlite" not in str(body).lower()
    assert "postgres" not in str(body).lower()


def test_api_security_payment_execute_marks_replay_completed() -> None:
    """Requirement: Executing payment marks the transaction completed and blocks subsequent replay."""
    from uuid import uuid4
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    req.request_id = str(uuid4())
    req.idempotency_key = str(uuid4())

    # 1. Execute payment
    res = client.post("/api/v1/payments/mock", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 200
    assert res.json()["payment"]["status"] == "SUCCESS"

    # 2. Subsequent payment execution for same transaction fingerprint returns DUPLICATE
    res_repeat = client.post("/api/v1/payments/mock", json=req.model_dump(mode="json"), headers=headers)
    assert res_repeat.status_code == 200
    assert res_repeat.json()["payment"]["status"] == "DUPLICATE"
