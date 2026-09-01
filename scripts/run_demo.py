from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.demo import demo_scenarios
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider


def main() -> None:
    engine = DecisionEngine()
    payments = MockPaymentProvider()
    for name, request in demo_scenarios().items():
        decision = engine.evaluate(request)
        payment = payments.execute(request, decision)
        print(f"{name}: {decision.decision} risk={decision.risk_level} payment={payment.status}")
        print(f"  reasons: {', '.join(decision.reason_codes)}")
        print(f"  audit: {decision.audit_hash}")


if __name__ == "__main__":
    main()

