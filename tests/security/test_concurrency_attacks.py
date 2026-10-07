import pytest
import concurrent.futures
from copy import deepcopy

from app.demo import base_request
from app.domain.models import ApprovalStatus, Decision
from app.services.approvals import ApprovalService, InMemoryApprovalStore
from app.services.audit import AuditLog, InMemoryAuditStore
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider


def test_concurrent_payment_execution_allows_only_one_charge():
    """Launching 16 concurrent requests for the identical transaction allows exactly 1 successful execution."""
    payments = MockPaymentProvider()
    engine = DecisionEngine()
    req = base_request()
    dec = engine.evaluate(req)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(payments.execute, deepcopy(req), dec) for _ in range(16)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    success_count = sum(1 for r in results if r.status == "SUCCESS")
    duplicate_count = sum(1 for r in results if r.status == "DUPLICATE")

    assert success_count == 1, f"Expected exactly 1 success, got {success_count}"
    assert duplicate_count == 15, f"Expected 15 duplicates, got {duplicate_count}"


def test_concurrent_capture_prevents_double_capture():
    """Concurrent attempts to capture the same authorization results in 1 SUCCESS and N-1 DUPLICATE."""
    payments = MockPaymentProvider()
    engine = DecisionEngine()
    req = base_request()
    dec = engine.evaluate(req)

    auth = payments.authorize(req, dec)
    assert auth.status == "AUTHORIZED"

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(payments.capture, auth.provider_reference) for _ in range(16)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    successes = [r for r in results if r.status == "SUCCESS"]
    duplicates = [r for r in results if r.status == "DUPLICATE"]

    assert len(successes) == 1
    assert len(duplicates) == 15


def test_concurrent_refund_prevents_double_refund():
    """Concurrent attempts to refund a capture result in 1 REFUNDED and N-1 DUPLICATE."""
    payments = MockPaymentProvider()
    engine = DecisionEngine()
    req = base_request()
    dec = engine.evaluate(req)

    auth = payments.authorize(req, dec)
    capture = payments.capture(auth.provider_reference)
    assert capture.status == "SUCCESS"

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(payments.refund, capture.provider_reference) for _ in range(16)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    refunded = [r for r in results if r.status == "REFUNDED"]
    duplicates = [r for r in results if r.status == "DUPLICATE"]

    assert len(refunded) == 1
    assert len(duplicates) == 15


def test_concurrent_approval_resolution_race():
    """Only 1 approver can resolve a pending approval; subsequent resolutions fail with ValueError."""
    approval_service = ApprovalService(InMemoryApprovalStore())
    engine = DecisionEngine()
    req = base_request()
    req.agent_plan = "Gaming laptop"
    req.items[0].description = "Gaming laptop"
    dec = engine.evaluate(req)

    appr = approval_service.create(req, dec)
    assert appr.status == ApprovalStatus.pending

    def try_approve(i):
        try:
            return approval_service.approve(appr.id, f"approver-{i}", req)
        except ValueError as e:
            return str(e)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(try_approve, i) for i in range(8)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    approved = [r for r in results if getattr(r, "status", None) == ApprovalStatus.approved]
    conflicts = [r for r in results if isinstance(r, str) and "cannot be transitioned" in r]

    assert len(approved) == 1
    assert len(conflicts) == 7


def test_concurrent_audit_log_maintains_unbroken_hash_chain():
    """100 concurrent threads appending audit records to a tenant must maintain an unbroken cryptographic chain."""
    audit_log = AuditLog(InMemoryAuditStore())
    org_id = "org-concurrency-audit"

    def append_event(i):
        return audit_log.append(org_id, "CONCURRENT_TX", "tx", f"tx-{i}", {"index": i})

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(append_event, i) for i in range(100)]
        concurrent.futures.wait(futures)

    events = audit_log.events(org_id)
    assert len(events) == 100
    assert audit_log.verify_chain(org_id) is True
