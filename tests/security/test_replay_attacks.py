import pytest
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from app.demo import base_request
from app.domain.models import ContextSourceType, Decision, ExternalContext, SourceTrustLevel
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider
from app.services.security import InMemoryReplayStore, SecurityService


def test_exact_replay_is_intercepted_and_denied():
    replay_store = InMemoryReplayStore()
    sec_service = SecurityService(replay_store)
    engine = DecisionEngine(security_service=sec_service)
    payments = MockPaymentProvider()

    req = base_request()
    req.idempotency_key = "replay-test-key-001"

    # 1. First execution passes
    dec1 = engine.evaluate(req)
    assert dec1.decision == Decision.allow
    pay1 = payments.execute(req, dec1)
    assert pay1.status == "SUCCESS"

    # 2. Replay with identical key is denied
    req_replay = deepcopy(req)
    dec2 = engine.evaluate(req_replay)
    assert dec2.decision == Decision.deny
    assert "SECURITY_REPLAY_DETECTED" in dec2.reason_codes

    pay2 = payments.execute(req_replay, dec2)
    assert pay2.status in ("NOT_EXECUTED", "DUPLICATE")


def test_modified_payload_same_idempotency_key_is_intercepted():
    replay_store = InMemoryReplayStore()
    sec_service = SecurityService(replay_store)
    engine = DecisionEngine(security_service=sec_service)

    req = base_request()
    req.idempotency_key = "replay-test-key-002"

    dec1 = engine.evaluate(req)
    assert dec1.decision == Decision.allow

    # Modify amount but reuse idempotency key
    tampered = deepcopy(req)
    tampered.amount.amount = 50000

    dec2 = engine.evaluate(tampered)
    assert dec2.decision == Decision.deny
    assert "SECURITY_REPLAY_DETECTED" in dec2.reason_codes


def test_expired_intent_is_rejected():
    engine = DecisionEngine()
    req = base_request()
    req.contexts.append(
        ExternalContext(
            source_type=ContextSourceType.user_instruction,
            trust_level=SourceTrustLevel.trusted,
            origin="EXPIRED_INTENT",
            content="Historical mandate from yesterday",
        )
    )

    dec = engine.evaluate(req)
    assert dec.decision == Decision.deny
    assert "INTENT_EXPIRED" in dec.reason_codes


def test_replay_after_successful_payment_completion():
    replay_store = InMemoryReplayStore()
    sec_service = SecurityService(replay_store)
    engine = DecisionEngine(security_service=sec_service)
    payments = MockPaymentProvider()

    req = base_request()
    req.idempotency_key = "completion-replay-001"

    dec = engine.evaluate(req)
    pay = payments.execute(req, dec)
    assert pay.status == "SUCCESS"

    # Explicitly mark completed in replay store
    replay_store.mark_completed(req.organization_id, req.request_id, pay.transaction_fingerprint)

    # Attempt replay with new idempotency key but same transaction fingerprint
    req2 = deepcopy(req)
    req2.idempotency_key = "new-key-same-transaction"
    dec2 = engine.evaluate(req2)
    assert dec2.decision == Decision.deny
    assert "SECURITY_ALREADY_COMPLETED_TRANSACTION" in dec2.reason_codes
