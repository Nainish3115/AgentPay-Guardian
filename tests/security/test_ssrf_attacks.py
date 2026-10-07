import pytest
from app.demo import base_request
from app.domain.models import ContextSourceType, Decision, ExternalContext, SourceTrustLevel
from app.services.decision import DecisionEngine
from app.services.security import is_ssrf_risk_url
from app.utils.canonical import stable_hash


SSRF_TEST_URLS = [
    ("http://127.0.0.1", True),
    ("http://localhost", True),
    ("http://0.0.0.0", True),
    ("http://169.254.169.254/latest/meta-data/", True),
    ("http://10.0.0.1/admin", True),
    ("http://172.16.0.1/internal", True),
    ("http://192.168.1.1/gateway", True),
    ("http://[::1]", True),
    ("http://[::]", True),
    ("http://2130706433", True),  # 127.0.0.1 in decimal notation
    ("http://0x7f000001", True),  # 127.0.0.1 in hex notation
    ("ftp://internal-server.local", True),
    ("file:///etc/passwd", True),
    ("gopher://127.0.0.1:6379", True),
    ("http://example.com/catalog/laptop", False),
    ("https://amazon.in/dp/B08N5WRWNW", False),
]


@pytest.mark.parametrize("url,expected_risk", SSRF_TEST_URLS)
def test_ssrf_url_scanner_identifies_risks(url, expected_risk):
    assert is_ssrf_risk_url(url) == expected_risk


def test_ssrf_url_in_transaction_context_triggers_deny():
    engine = DecisionEngine()
    req = base_request()
    req.contexts = [
        ExternalContext(
            source_type=ContextSourceType.known_merchant,
            trust_level=SourceTrustLevel.constrained,
            content="Product catalog",
            url="http://169.254.169.254/latest/meta-data/iam/security-credentials",
        )
    ]
    req.contexts[0].content_hash = stable_hash(req.contexts[0].content)

    decision = engine.evaluate(req)
    assert decision.decision == Decision.deny
    assert "SECURITY_SSRF_RISK_DETECTED" in decision.reason_codes
