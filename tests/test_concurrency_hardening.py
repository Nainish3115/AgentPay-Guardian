from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
import pytest
from fastapi.testclient import TestClient

from app.demo import base_request
from app.domain.models import Decision, EvaluationResponse, ApprovalStatus
from app.main import app
from app.services.payments import MockPaymentProvider
from app.services.approvals import ApprovalService, InMemoryApprovalStore
from app.services.security import SecurityService, InMemoryReplayStore
from app.services.intent import IntentService
from tests.test_api import get_auth_headers

client = TestClient(app)


def test_concurrent_duplicate_payment_execution() -> None:
    """Requirement: Concurrently executing the same transaction must succeed exactly once without duplicates."""
    provider = MockPaymentProvider()
    request = base_request()
    decision = EvaluationResponse.model_construct(decision=Decision.allow)

    def execute_payment() -> str:
        return provider.execute(request, decision).status

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(lambda _: execute_payment(), range(16)))

    assert statuses.count("SUCCESS") == 1
    assert statuses.count("DUPLICATE") == 15


def test_concurrent_capture_only_succeeds_once() -> None:
    """Requirement: Concurrently capturing the same authorized payment must succeed once."""
    provider = MockPaymentProvider()
    request = base_request()
    decision = EvaluationResponse.model_construct(decision=Decision.allow)
    auth = provider.authorize(request, decision)
    assert auth.status == "AUTHORIZED"
    ref = auth.provider_reference
    assert ref is not None

    def capture_call() -> str:
        return provider.capture(ref).status

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(lambda _: capture_call(), range(16)))

    assert statuses.count("SUCCESS") == 1
    assert statuses.count("DUPLICATE") == 15


def test_concurrent_refund_only_succeeds_once() -> None:
    """Requirement: Concurrently refunding the same capture must succeed once."""
    provider = MockPaymentProvider()
    request = base_request()
    decision = EvaluationResponse.model_construct(decision=Decision.allow)
    exec_res = provider.execute(request, decision)
    assert exec_res.status == "SUCCESS"
    cap_ref = exec_res.provider_reference
    assert cap_ref is not None

    def refund_call() -> str:
        return provider.refund(cap_ref).status

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(lambda _: refund_call(), range(16)))

    assert statuses.count("REFUNDED") == 1
    assert statuses.count("DUPLICATE") == 15


def test_invalid_payment_state_machine_transitions() -> None:
    """Requirement: Invalid payment state transitions must be denied."""
    provider = MockPaymentProvider()
    request = base_request()

    # 1. Capture without valid authorization -> FAILED
    fake_cap = provider.capture("fake_auth_reference")
    assert fake_cap.status == "FAILED"

    # 2. Refund uncaptured payment -> FAILED
    fake_ref = provider.refund("fake_capture_reference")
    assert fake_ref.status == "FAILED"

    # 3. Denied decision cannot be authorized or executed
    decision_deny = EvaluationResponse.model_construct(decision=Decision.deny)
    deny_auth = provider.authorize(request, decision_deny)
    assert deny_auth.status == "NOT_AUTHORIZED"
    assert deny_auth.provider_reference is None

    exec_deny = provider.execute(request, decision_deny)
    assert exec_deny.status == "NOT_EXECUTED"


def test_concurrent_approval_resolution_races() -> None:
    """Requirement: Two concurrent approve requests for the same approval must only transition once."""
    store = InMemoryApprovalStore()
    service = ApprovalService(store=store)

    request = base_request()
    decision = EvaluationResponse.model_construct(
        decision=Decision.human_approval_required, reason_codes=["RISK_HIGH"], evidence=[], checks={}
    )
    approval = service.create(request, decision)
    assert approval.status == ApprovalStatus.pending

    results: list[tuple[str, str]] = []

    def try_approve(reviewer: str) -> tuple[str, str]:
        try:
            res = service.approve(approval.id, reviewer, request)
            return ("SUCCESS", res.status.value)
        except ValueError as err:
            return ("REJECTED", str(err))

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda i: try_approve(f"reviewer-{i}"), range(8)))

    # Exactly 1 approve should succeed and the rest should be rejected because state is no longer pending
    success_count = sum(1 for status, _ in results if status == "SUCCESS")
    rejected_count = sum(1 for status, _ in results if status == "REJECTED")

    assert success_count == 1
    assert rejected_count == 7


def test_invalid_approval_state_transitions() -> None:
    """Requirement: Approvals cannot be approved after being denied, expired, or cancelled."""
    store = InMemoryApprovalStore()
    service = ApprovalService(store=store, ttl_minutes=1)

    request = base_request()
    decision = EvaluationResponse.model_construct(
        decision=Decision.human_approval_required, reason_codes=["RISK_HIGH"], evidence=[], checks={}
    )

    # 1. Deny then attempt approve
    appr1 = service.create(request, decision)
    denied = service.deny(appr1.id, "reviewer-1")
    assert denied.status == ApprovalStatus.denied

    with pytest.raises(ValueError, match="cannot be transitioned from status: DENIED"):
        service.approve(appr1.id, "reviewer-2", request)

    # 2. Expired approval cannot be approved
    appr2 = service.create(request, decision)
    appr2.requested_at = datetime.now(UTC) - timedelta(minutes=10)
    store.save(appr2)

    expired = service.approve(appr2.id, "reviewer-1", request)
    assert expired.status == ApprovalStatus.expired

    # Subsequent approve attempt should fail
    with pytest.raises(ValueError, match="cannot be transitioned from status: EXPIRED"):
        service.approve(appr2.id, "reviewer-1", request)


def test_modified_intent_cannot_use_previous_approval() -> None:
    """Requirement: Tampered transaction cannot execute or be approved against original freeze hash."""
    service = ApprovalService(store=InMemoryApprovalStore())
    request = base_request()
    decision = EvaluationResponse.model_construct(
        decision=Decision.human_approval_required, reason_codes=["RISK"], evidence=[], checks={}
    )
    approval = service.create(request, decision)

    # Modify amount
    tampered = base_request()
    tampered.request_id = request.request_id
    tampered.amount.amount = 999999.0

    res = service.approve(approval.id, "reviewer-admin", tampered)
    assert res.status == ApprovalStatus.cancelled
    assert res.reviewer_decision == "TRANSACTION_CHANGED"


def test_expired_intent_verification_fails() -> None:
    """Requirement: An intent with an expired timestamp cannot be verified/executed."""
    intent_service = IntentService()
    request = base_request()
    request.original_user_intent = "Purchase office laptop under 80000 INR"
    from app.domain.models import ExternalContext, SourceTrustLevel
    request.contexts.append(
        ExternalContext(
            source_type="USER_INSTRUCTION",
            origin="EXPIRED_INTENT",
            trust_level=SourceTrustLevel.trusted,
            content="Expired intent token",
        )
    )

    res = intent_service.verify(request)
    assert res.status == "FAIL"
    assert "INTENT_EXPIRED" in res.reason_codes


def test_concurrent_cross_tenant_approval_and_execution_denied() -> None:
    """Requirement: Cross-tenant concurrent operations must strictly respect tenant boundaries."""
    org_demo_headers = get_auth_headers("admin@demo.com")
    org_other_headers = get_auth_headers("other@other.com")

    # 1. org-demo creates approval
    tx = base_request()
    create_res = client.post("/api/v1/approvals", json=tx.model_dump(mode="json"), headers=org_demo_headers)
    assert create_res.status_code == 200
    approval_id = create_res.json()["id"]

    # 2. org-other attempts concurrent approve on org-demo's approval
    def attempt_cross_approve() -> int:
        r = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            json={"organization_id": "org-other", "reviewer": "attacker", "transaction": tx.model_dump(mode="json")},
            headers=org_other_headers,
        )
        return r.status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(lambda _: attempt_cross_approve(), range(8)))

    # All cross-tenant attempts MUST be 404
    assert set(codes) == {404}


def test_concurrent_audit_chain_integrity() -> None:
    """Requirement: Concurrent audit event appends for the same tenant must not fork or break the hash chain."""
    from app.services.audit import AuditLog, InMemoryAuditStore

    audit = AuditLog(InMemoryAuditStore())
    org = "org-concurrency-test"

    def append_event(i: int) -> str:
        evt = audit.append(org, "DECISION_CREATED", "transaction", f"tx-{i}", {"index": i})
        return evt.event_hash

    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes = list(pool.map(append_event, range(32)))

    assert len(hashes) == 32
    assert len(set(hashes)) == 32
    # Verify blockchain-style hash chain integrity
    assert audit.verify_chain(org) is True
