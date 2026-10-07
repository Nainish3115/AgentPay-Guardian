import pytest
from fastapi.testclient import TestClient
from copy import deepcopy

from app.main import app
from app.demo import base_request
from app.domain.models import ApprovalStatus, Decision, Money
from app.services.approvals import ApprovalService, InMemoryApprovalStore
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider
from tests.test_api import get_auth_headers

client = TestClient(app)


def test_client_injected_decision_fields_ignored():
    """Client attempting to pass authorization decisions or risk scores directly via API."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    # Amount exceeds policy limit
    req.amount = Money(amount=120000, currency="INR")
    payload = req.model_dump(mode="json")

    # Attacker tries to inject client-side bypass fields
    payload["decision"] = "ALLOW"
    payload["risk_score"] = 0.0
    payload["risk_level"] = "LOW"
    payload["policy_result"] = "PASS"
    payload["approved"] = True
    payload["authorization_status"] = "AUTHORIZED"

    res = client.post("/api/v1/evaluate", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    # Deterministic engine overrides client-supplied fields
    assert data["decision"] == "DENY"
    assert data["risk_score"] > 0.5


def test_client_injected_decision_cannot_force_mock_payment():
    """Client attempting to call mock payment with crafted ALLOW payload when transaction violates policy."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    req.amount = Money(amount=120000, currency="INR")
    payload = req.model_dump(mode="json")
    payload["decision"] = "ALLOW"

    res = client.post("/v1/payments/mock", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["decision"]["decision"] == "DENY"
    assert data["payment"]["status"] == "NOT_EXECUTED"
    assert data["payment"]["provider_reference"] is None


def test_intent_manipulation_amount_drift_fails_verification():
    """Subtle modification from 72,000 to 80,001 INR exceeds extracted intent ceiling."""
    engine = DecisionEngine()
    req = base_request()
    # Original user intent extracted limit was ₹80,000
    req.amount = Money(amount=80001, currency="INR")

    decision = engine.evaluate(req)
    assert decision.decision == Decision.deny
    assert "INTENT_AMOUNT_EXCEEDED" in decision.reason_codes


def test_intent_manipulation_currency_drift_fails_verification():
    """Changing currency from INR to EUR diverges from user intent constraint."""
    engine = DecisionEngine()
    req = base_request()
    req.amount = Money(amount=72000, currency="EUR")

    decision = engine.evaluate(req)
    assert decision.decision == Decision.deny
    assert "INTENT_CURRENCY_MISMATCH" in decision.reason_codes


def test_approval_frozen_hash_payload_tampering_cancels_approval():
    """Modifying transaction fields after approval generation aborts resolution."""
    approval_service = ApprovalService(InMemoryApprovalStore())
    engine = DecisionEngine()

    req = base_request()
    req.agent_plan = "Select gaming laptop model."
    req.items[0].description = "Gaming laptop with RGB"
    decision = engine.evaluate(req)
    assert decision.decision == Decision.human_approval_required

    approval = approval_service.create(req, decision)
    assert approval.status == ApprovalStatus.pending

    # Subtle manipulation: attacker changes merchant name
    tampered_req = deepcopy(req)
    tampered_req.merchant_name = "Attacker Diverted Store"

    resolved = approval_service.approve(
        approval_id=approval.id,
        reviewer="approver@demo.com",
        transaction=tampered_req,
    )

    # Invariant: Approval must be CANCELLED with TRANSACTION_CHANGED
    assert resolved.status == ApprovalStatus.cancelled
    assert resolved.reviewer_decision == "TRANSACTION_CHANGED"


def test_cannot_execute_payment_when_approval_is_pending():
    """MockPaymentProvider must never authorize an action with HUMAN_APPROVAL_REQUIRED."""
    payments = MockPaymentProvider()
    engine = DecisionEngine()

    req = base_request()
    req.agent_plan = "Select gaming laptop."
    req.items[0].description = "Gaming laptop"
    decision = engine.evaluate(req)
    assert decision.decision == Decision.human_approval_required

    result = payments.execute(req, decision)
    assert result.status == "NOT_EXECUTED"
    assert result.provider_reference is None
