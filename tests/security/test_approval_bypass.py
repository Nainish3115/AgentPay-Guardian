import pytest
from datetime import UTC, datetime, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.demo import base_request
from app.domain.models import ApprovalStatus, Decision
from app.services.approvals import ApprovalService, InMemoryApprovalStore
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider
from tests.test_api import get_auth_headers

client = TestClient(app)


def test_rejected_approval_cannot_authorize_payment():
    approval_service = ApprovalService(InMemoryApprovalStore())
    engine = DecisionEngine()
    payments = MockPaymentProvider()

    req = base_request()
    req.agent_plan = "Gaming laptop"
    req.items[0].description = "Gaming laptop"
    dec = engine.evaluate(req)

    appr = approval_service.create(req, dec)
    # Reviewer denies
    denied = approval_service.deny(appr.id, "lead@demo.com")
    assert denied.status == ApprovalStatus.denied

    # Attacker attempts to execute payment
    res = payments.execute(req, dec)
    assert res.status == "NOT_EXECUTED"
    assert res.provider_reference is None


def test_expired_approval_cannot_be_approved():
    # TTL of 1 minute
    approval_service = ApprovalService(InMemoryApprovalStore(), ttl_minutes=1)
    engine = DecisionEngine()

    req = base_request()
    req.agent_plan = "Gaming laptop"
    req.items[0].description = "Gaming laptop"
    dec = engine.evaluate(req)

    appr = approval_service.create(req, dec)
    # Simulate time passing beyond TTL
    appr.requested_at = datetime.now(UTC) - timedelta(minutes=5)
    approval_service.store.save(appr)

    resolved = approval_service.approve(appr.id, "approver@demo.com", req)
    assert resolved.status == ApprovalStatus.expired


def test_cannot_approve_already_approved_request():
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    req.agent_plan = "Gaming laptop"
    req.items[0].description = "Gaming laptop"

    # Create approval via API
    res_create = client.post("/api/v1/approvals", json=req.model_dump(mode="json"), headers=headers)
    assert res_create.status_code == 200
    approval_id = res_create.json()["id"]

    # First approve succeeds
    approve_body = {"reviewer": "admin@demo.com", "transaction": req.model_dump(mode="json")}
    res_appr1 = client.post(f"/api/v1/approvals/{approval_id}/approve", json=approve_body, headers=headers)
    assert res_appr1.status_code == 200
    assert res_appr1.json()["status"] == "APPROVED"

    # Second approve fails with 409 Conflict
    res_appr2 = client.post(f"/api/v1/approvals/{approval_id}/approve", json=approve_body, headers=headers)
    assert res_appr2.status_code == 409
    assert "cannot be transitioned" in res_appr2.json()["error"]["message"]


def test_unauthorized_role_cannot_approve():
    viewer_headers = get_auth_headers("viewer@demo.com")
    analyst_headers = get_auth_headers("analyst@demo.com")
    admin_headers = get_auth_headers("admin@demo.com")

    req = base_request()
    res_create = client.post("/api/v1/approvals", json=req.model_dump(mode="json"), headers=admin_headers)
    approval_id = res_create.json()["id"]
    approve_body = {"reviewer": "admin@demo.com", "transaction": req.model_dump(mode="json")}

    # VIEWER cannot approve
    res_viewer = client.post(f"/api/v1/approvals/{approval_id}/approve", json=approve_body, headers=viewer_headers)
    assert res_viewer.status_code == 403

    # SECURITY_ANALYST cannot approve (only ADMIN or APPROVER)
    res_analyst = client.post(f"/api/v1/approvals/{approval_id}/approve", json=approve_body, headers=analyst_headers)
    assert res_analyst.status_code == 403
