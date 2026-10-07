import pytest
from app.demo import base_request
from app.domain.models import Decision
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider


def test_invalid_transition_capture_without_authorization():
    payments = MockPaymentProvider()
    res = payments.capture("mockauth_nonexistent_reference")
    assert res.status == "FAILED"
    assert res.message == "Unknown authorization."


def test_invalid_transition_refund_without_capture():
    payments = MockPaymentProvider()
    res = payments.refund("mockcapture_nonexistent_reference")
    assert res.status == "FAILED"
    assert res.message == "Cannot refund uncaptured payment."


def test_invalid_transition_duplicate_capture():
    payments = MockPaymentProvider()
    engine = DecisionEngine()
    req = base_request()
    dec = engine.evaluate(req)

    auth = payments.authorize(req, dec)
    assert auth.status == "AUTHORIZED"

    cap1 = payments.capture(auth.provider_reference)
    assert cap1.status == "SUCCESS"

    cap2 = payments.capture(auth.provider_reference)
    assert cap2.status == "DUPLICATE"
    assert cap2.message == "Payment already captured."


def test_invalid_transition_duplicate_refund():
    payments = MockPaymentProvider()
    engine = DecisionEngine()
    req = base_request()
    dec = engine.evaluate(req)

    auth = payments.authorize(req, dec)
    cap = payments.capture(auth.provider_reference)
    assert cap.status == "SUCCESS"

    ref1 = payments.refund(cap.provider_reference)
    assert ref1.status == "REFUNDED"

    ref2 = payments.refund(cap.provider_reference)
    assert ref2.status == "DUPLICATE"
    assert ref2.message == "Refund already processed."
