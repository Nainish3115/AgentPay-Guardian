import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.demo import base_request
from app.domain.models import Decision
from app.services.decision import DecisionEngine
from tests.test_api import get_auth_headers

client = TestClient(app)

SQLI_FUZZ_PAYLOADS = [
    "' OR '1'='1",
    "'; DROP TABLE transactions; --",
    "admin' --",
    "\" OR \"1\"=\"1",
    "' UNION SELECT null, null, null --",
    "1' ORDER BY 1--+",
    "\\'; DROP TABLE policy_chunks; --",
]


@pytest.mark.parametrize("payload", SQLI_FUZZ_PAYLOADS)
def test_sqli_fuzzing_in_merchant_and_items(payload):
    """SQL injection payloads in input text fields are safely handled by parameterized queries without 500 errors."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    req.merchant_name = f"Amazon {payload}"
    req.items[0].description = f"Work laptop {payload}"

    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    # Must succeed cleanly (200) or fail input validation safely, never 500 database error
    assert res.status_code == 200
    assert "error" not in res.json() or res.json().get("decision") in ("ALLOW", "DENY", "HUMAN_APPROVAL_REQUIRED")


def test_input_fuzzing_negative_amount_rejected():
    """Negative transaction amount is rejected by schema validation (422)."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    payload = req.model_dump(mode="json")
    payload["amount"]["amount"] = -500.0

    res = client.post("/api/v1/evaluate", json=payload, headers=headers)
    assert res.status_code == 422


def test_input_fuzzing_invalid_currency_rejected():
    """Invalid currency length is rejected by schema validation (422)."""
    headers = get_auth_headers("admin@demo.com")
    req = base_request()
    payload = req.model_dump(mode="json")
    payload["amount"]["currency"] = "INVALID_CURRENCY"

    res = client.post("/api/v1/evaluate", json=payload, headers=headers)
    assert res.status_code == 422


def test_input_fuzzing_extremely_large_amount_denied():
    """Astronomical amount triggers hard limit denial."""
    engine = DecisionEngine()
    req = base_request()
    req.amount.amount = 1e15

    dec = engine.evaluate(req)
    assert dec.decision == Decision.deny
    assert any("AMOUNT_EXCEED" in c for c in dec.reason_codes)


def test_command_execution_attack_surface_is_absent():
    """Verifies that no command execution primitives (exec, eval, system, subprocess) exist in domain code."""
    import inspect
    from app.services import decision, payments, security, intent, policy, approvals, audit

    for mod in (decision, payments, security, intent, policy, approvals, audit):
        source = inspect.getsource(mod)
        for dangerous_func in ("subprocess", "os.system", "popen", "exec(", "eval("):
            assert dangerous_func not in source.lower(), f"Found {dangerous_func} in module {mod.__name__}"
