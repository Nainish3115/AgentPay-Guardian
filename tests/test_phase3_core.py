from datetime import UTC, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

from app.demo import base_request
from app.domain.models import ApprovalStatus, Decision, Money
from app.services.approvals import ApprovalService, InMemoryApprovalStore
from app.services.audit import AuditLog, InMemoryAuditStore
from app.services.decision import DecisionEngine
from app.services.intent import IntentService
from app.services.payments import MockPaymentProvider
from app.services.policy import MachinePolicyConstraint, PolicyDocument, PolicyRule, PolicyService, InMemoryPolicyStore
from app.services.rag import PolicyRAGService
from app.services.security import InMemoryReplayStore, SecurityService
from app.services.transactions import InMemoryTransactionStore


def test_expired_authorization_is_denied() -> None:
    request = base_request()
    request.idempotency_key = "expired-auth"
    request.authorization.valid_until = datetime.now(UTC) - timedelta(minutes=1)

    response = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)

    assert response.decision == Decision.deny
    assert "AUTH_EXPIRED_OR_NOT_YET_VALID" in response.reason_codes


def test_policy_versioning_uses_effective_policy() -> None:
    request = base_request()
    request.created_at = datetime(2026, 6, 1, tzinfo=UTC)
    old_policy = PolicyDocument(
        policy_id="corp",
        name="Corporate Policy",
        version="1",
        organization_id=request.organization_id,
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_until=datetime(2026, 5, 1, tzinfo=UTC),
        rules=[
            PolicyRule(
                rule_id="OLD",
                description="Expired small limit.",
                condition={"agent_type": request.agent.agent_type},
                constraints=[
                    MachinePolicyConstraint(
                        constraint_type="MAX_AMOUNT",
                        parameters={"amount": 1, "currency": "INR"},
                        reason_code="POLICY_AMOUNT_EXCEEDED",
                        description="Expired rule.",
                    )
                ],
            )
        ],
    )
    active_policy = PolicyDocument(
        policy_id="corp",
        name="Corporate Policy",
        version="2",
        organization_id=request.organization_id,
        effective_from=datetime(2026, 5, 1, tzinfo=UTC),
        rules=[
            PolicyRule(
                rule_id="ACTIVE",
                description="Active larger limit.",
                condition={"agent_type": request.agent.agent_type},
                constraints=[
                    MachinePolicyConstraint(
                        constraint_type="MAX_AMOUNT",
                        parameters={"amount": 80000, "currency": "INR"},
                        reason_code="POLICY_AMOUNT_EXCEEDED",
                        description="Active rule.",
                    )
                ],
            )
        ],
    )

    result = PolicyService(store=InMemoryPolicyStore([old_policy, active_policy])).evaluate(request)

    assert result.status == "PASS"
    assert result.metadata["applied_policy_versions"] == ["corp@2"]


def test_intent_extraction_generates_stable_hash() -> None:
    service = IntentService()
    first = service.extract("Buy a work laptop under ₹80,000.")
    second = service.extract("Buy a work laptop under ₹80,000.")

    assert first.intent_hash == second.intent_hash
    assert first.max_amount == 80000
    assert "gaming" in first.forbidden_attributes


def test_intent_hash_mismatch_denies_transaction() -> None:
    request = base_request()
    request.idempotency_key = "bad-intent-hash"
    request.intent_hash = "tampered"

    response = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)

    assert response.decision == Decision.deny
    assert "INTENT_HASH_MISMATCH" in response.reason_codes


def test_approval_invalidates_if_transaction_changes() -> None:
    service = ApprovalService(InMemoryApprovalStore())
    request = base_request()
    request.agent_plan = "Buy a gaming laptop."
    request.items[0].description = "Gaming laptop"
    decision = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)
    approval = service.create(request, decision)

    changed = request.model_copy(deep=True)
    changed.amount = Money(amount=79000, currency="INR")
    resolved = service.approve(approval.id, "reviewer-1", changed)

    assert resolved.status == ApprovalStatus.cancelled
    assert resolved.reviewer_decision == "TRANSACTION_CHANGED"


def test_mock_payment_requires_allow_decision() -> None:
    request = base_request()
    request.amount = Money(amount=95000, currency="INR")
    request.idempotency_key = "payment-blocked"
    decision = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)
    payment = MockPaymentProvider().execute(request, decision)

    assert decision.decision == Decision.deny
    assert payment.status == "NOT_EXECUTED"


def test_audit_chain_verification_detects_tampering() -> None:
    audit = AuditLog(InMemoryAuditStore())
    audit.append("org-a", "ONE", "entity", "1", {"value": 1})
    audit.append("org-a", "TWO", "entity", "2", {"value": 2})
    assert audit.verify_chain("org-a")
    audit.events("org-a")[1].previous_event_hash = "tampered"
    assert not audit.verify_chain("org-a")


def test_policy_service_adds_retrieved_grounded_evidence() -> None:
    rag = PolicyRAGService()
    request = base_request()
    rag.ingest_markdown(
        organization_id=request.organization_id,
        policy_id="corp-purchasing",
        policy_name="Corporate Purchasing Policy",
        policy_version="4.2",
        document_id="doc-1",
        content="# Section 4.1\nEmployee shopping agents may purchase approved work equipment in India up to INR 80000.",
    )

    response = PolicyService(store=InMemoryPolicyStore(), retriever=rag).evaluate(request)

    assert response.status == "PASS"
    assert any(item.evidence_type == "policy_chunk" for item in response.evidence)


def test_same_authorization_with_different_idempotency_is_not_replay() -> None:
    local_engine = DecisionEngine(security_service=SecurityService(InMemoryReplayStore()))
    first = base_request()
    second = base_request()
    second.request_id = "different-transaction"
    second.idempotency_key = "different-idempotency"

    assert local_engine.evaluate(first).decision == Decision.allow
    assert local_engine.evaluate(second).decision == Decision.allow


def test_already_completed_transaction_is_denied() -> None:
    store = InMemoryReplayStore()
    security = SecurityService(store)
    request = base_request()
    fingerprint = MockPaymentProvider()._fingerprint(request)
    store.mark_completed(request.organization_id, request.request_id, fingerprint)

    result = security.evaluate(request)

    assert result.status == "FAIL"
    assert "SECURITY_ALREADY_COMPLETED_TRANSACTION" in result.reason_codes


def test_concurrent_duplicate_requests_only_record_once() -> None:
    store = InMemoryReplayStore()

    def attempt() -> bool:
        return store.check_and_record("org", "auth", "idem")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: attempt(), range(32)))

    assert results.count(True) == 1
    assert results.count(False) == 31


def test_transaction_store_is_tenant_filtered() -> None:
    store = InMemoryTransactionStore()
    request = base_request()
    decision = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)
    store.save(request, decision)

    assert store.get(request.organization_id, request.request_id) is not None
    assert store.get("other-org", request.request_id) is None


def test_approval_list_is_tenant_filtered() -> None:
    service = ApprovalService(InMemoryApprovalStore())
    request = base_request()
    decision = DecisionEngine(security_service=SecurityService(InMemoryReplayStore())).evaluate(request)
    service.create(request, decision)

    assert len(service.list_for_org(request.organization_id)) == 1
    assert service.list_for_org("other-org") == []


def test_audit_read_is_tenant_filtered() -> None:
    audit = AuditLog(InMemoryAuditStore())
    audit.append("org-a", "DECISION_CREATED", "transaction", "tx-1", {"decision": "ALLOW"})

    assert len(audit.events("org-a")) == 1
    assert audit.events("org-b") == []
