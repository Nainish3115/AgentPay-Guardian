import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.demo import base_request
from tests.test_api import get_auth_headers

client = TestClient(app)


def test_tenant_b_cannot_read_tenant_a_transaction_by_id():
    """IDOR attack: Tenant B attempting to read Tenant A's transaction returns 404."""
    admin_a = get_auth_headers("admin@demo.com")  # org-demo
    admin_b = get_auth_headers("other@other.com")  # org-other

    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=admin_a)
    assert res.status_code == 200

    # Tenant B tries to fetch Tenant A's transaction
    res_idor = client.get(f"/api/v1/transactions/{req.request_id}", headers=admin_b)
    assert res_idor.status_code == 404
    assert res_idor.json()["error"]["message"] == "transaction not found"


def test_tenant_b_cannot_approve_tenant_a_approval():
    """IDOR attack: Tenant B attempting to resolve Tenant A's approval returns 404."""
    admin_a = get_auth_headers("admin@demo.com")
    admin_b = get_auth_headers("other@other.com")

    req = base_request()
    res = client.post("/api/v1/approvals", json=req.model_dump(mode="json"), headers=admin_a)
    assert res.status_code == 200
    approval_id = res.json()["id"]

    # Tenant B attempts to approve Tenant A's pending approval
    approve_body = {"reviewer": "other@other.com", "transaction": req.model_dump(mode="json")}
    res_idor = client.post(f"/api/v1/approvals/{approval_id}/approve", json=approve_body, headers=admin_b)
    assert res_idor.status_code == 404
    assert res_idor.json()["error"]["message"] == "approval not found"


def test_tenant_parameter_tampering_query_and_body_ignored():
    """Client attempting to spoof organization_id in query params or body is bound to JWT org."""
    admin_demo = get_auth_headers("admin@demo.com")

    req = base_request()
    payload = req.model_dump(mode="json")
    payload["organization_id"] = "org-spoofed-target"

    res = client.post("/api/v1/evaluate?organization_id=org-spoofed-query", json=payload, headers=admin_demo)
    assert res.status_code == 200

    # Query transaction list for org-demo
    tx_res = client.get(f"/api/v1/transactions/{req.request_id}", headers=admin_demo)
    assert tx_res.status_code == 200
    assert tx_res.json()["transaction"]["organization_id"] == "org-demo"


def test_tenant_audit_trail_isolation():
    """Tenant B reading audit trail cannot see Tenant A's audit records."""
    admin_a = get_auth_headers("admin@demo.com")
    admin_b = get_auth_headers("other@other.com")

    # Ingest action under org-demo
    req = base_request()
    client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=admin_a)

    res_audit_a = client.get("/api/v1/audit", headers=admin_a)
    assert res_audit_a.status_code == 200
    assert res_audit_a.json()["organization_id"] == "org-demo"

    res_audit_b = client.get("/api/v1/audit", headers=admin_b)
    assert res_audit_b.status_code == 200
    assert res_audit_b.json()["organization_id"] == "org-other"
    # Ensure no org-demo events leaked into org-other
    assert all(e["entity_id"] != req.request_id for e in res_audit_b.json()["events"])
