from dataclasses import dataclass
from uuid import uuid4

from app.domain.models import Decision, EvaluationResponse, TransactionRequest


@dataclass(frozen=True)
class PaymentResult:
    status: str
    provider_reference: str | None
    message: str


class MockPaymentProvider:
    def execute(self, request: TransactionRequest, decision: EvaluationResponse) -> PaymentResult:
        if decision.decision != Decision.allow:
            return PaymentResult(status="NOT_EXECUTED", provider_reference=None, message="Decision was not ALLOW.")
        return PaymentResult(
            status="SUCCESS",
            provider_reference=f"mockpay_{uuid4()}",
            message="Mock payment captured successfully.",
        )

