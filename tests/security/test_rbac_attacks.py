import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.demo import base_request
from tests.test_api import get_auth_headers

client = TestClient(app)


ROLES = {
    "ADMIN": "admin@demo.com",
    "SECURITY_ANALYST": "analyst@demo.com",
    "APPROVER": "approver@demo.com",
    "VIEWER": "viewer@demo.com",
}


def test_rbac_policy_ingestion_matrix():
    """Policy ingestion is restricted to ADMIN and SECURITY_ANALYST."""
    policy_payload = {
        "policy_id": "test-rbac-policy",
        "policy_name": "RBAC Test",
        "policy_version": "1.0",
        "document_id": "doc-01",
        "content": "Policy rule: laptops allowed up to 80000.",
    }

    expected = {
        "ADMIN": 200,
        "SECURITY_ANALYST": 200,
        "APPROVER": 403,
        "VIEWER": 403,
    }

    for role, email in ROLES.items():
        headers = get_auth_headers(email)
        res = client.post("/api/v1/policies/ingest", json=policy_payload, headers=headers)
        assert res.status_code == expected[role], f"Role {role} expected {expected[role]}, got {res.status_code}"


def test_rbac_audit_read_matrix():
    """Audit logs are restricted to ADMIN and SECURITY_ANALYST."""
    expected = {
        "ADMIN": 200,
        "SECURITY_ANALYST": 200,
        "APPROVER": 403,
        "VIEWER": 403,
    }

    for role, email in ROLES.items():
        headers = get_auth_headers(email)
        res = client.get("/api/v1/audit", headers=headers)
        assert res.status_code == expected[role], f"Role {role} expected {expected[role]}, got {res.status_code}"


def test_rbac_approval_resolution_matrix():
    """Approvals can only be approved/denied by ADMIN and APPROVER."""
    admin_headers = get_auth_headers("admin@demo.com")

    # ADMIN: 200, APPROVER: 200, SECURITY_ANALYST: 403, VIEWER: 403
    expected = {
        "ADMIN": 200,
        "APPROVER": 200,
        "SECURITY_ANALYST": 403,
        "VIEWER": 403,
    }

    for role, email in ROLES.items():
        # Create fresh approval for testing each role
        req = base_request()
        req.agent_plan = f"Gaming laptop for role {role}"
        req.items[0].description = "Gaming laptop"
        res_create = client.post("/api/v1/approvals", json=req.model_dump(mode="json"), headers=admin_headers)
        approval_id = res_create.json()["id"]

        headers = get_auth_headers(email)
        body = {"reviewer": email, "transaction": req.model_dump(mode="json")}
        res = client.post(f"/api/v1/approvals/{approval_id}/approve", json=body, headers=headers)
        assert res.status_code == expected[role], f"Role {role} expected {expected[role]}, got {res.status_code}"


def test_rbac_transactions_read_accessible_to_all_authenticated_roles():
    """All authenticated tenant roles can view transaction listings."""
    for role, email in ROLES.items():
        headers = get_auth_headers(email)
        res = client.get("/api/v1/transactions", headers=headers)
        assert res.status_code == 200, f"Role {role} failed to read transactions"
