from dataclasses import dataclass
from uuid import uuid4

from app.domain.models import Decision, EvaluationResponse, TransactionRequest
from app.utils.canonical import stable_hash


@dataclass(frozen=True)
class PaymentResult:
    status: str
    provider_reference: str | None
    message: str
    transaction_fingerprint: str | None = None


class MockPaymentProvider:
    def __init__(self) -> None:
        self._authorizations: dict[str, PaymentResult] = {}
        self._captures: dict[str, PaymentResult] = {}
        self._refunds: dict[str, PaymentResult] = {}

    def authorize(self, request: TransactionRequest, decision: EvaluationResponse) -> PaymentResult:
        if decision.decision != Decision.allow:
            return PaymentResult(
                status="NOT_AUTHORIZED",
                provider_reference=None,
                message="Guardian decision was not ALLOW.",
                transaction_fingerprint=self._fingerprint(request),
            )
        reference = f"mockauth_{uuid4()}"
        result = PaymentResult(
            status="AUTHORIZED",
            provider_reference=reference,
            message="Mock payment authorized.",
            transaction_fingerprint=self._fingerprint(request),
        )
        self._authorizations[reference] = result
        return result

    def capture(self, provider_reference: str) -> PaymentResult:
        authorization = self._authorizations.get(provider_reference)
        if authorization is None:
            return PaymentResult(status="FAILED", provider_reference=None, message="Unknown authorization.")
        if provider_reference in self._captures:
            return PaymentResult(
                status="DUPLICATE",
                provider_reference=provider_reference,
                message="Payment already captured.",
                transaction_fingerprint=authorization.transaction_fingerprint,
            )
        result = PaymentResult(
            status="SUCCESS",
            provider_reference=f"mockpay_{uuid4()}",
            message="Mock payment captured successfully.",
            transaction_fingerprint=authorization.transaction_fingerprint,
        )
        self._captures[provider_reference] = result
        return result

    def refund(self, capture_reference: str) -> PaymentResult:
        if capture_reference in self._refunds:
            return PaymentResult(status="DUPLICATE", provider_reference=capture_reference, message="Refund already processed.")
        result = PaymentResult(status="REFUNDED", provider_reference=f"mockrefund_{uuid4()}", message="Mock refund processed.")
        self._refunds[capture_reference] = result
        return result

    def execute(self, request: TransactionRequest, decision: EvaluationResponse) -> PaymentResult:
        authorization = self.authorize(request, decision)
        if authorization.status != "AUTHORIZED" or authorization.provider_reference is None:
            return PaymentResult(
                status="NOT_EXECUTED",
                provider_reference=None,
                message=authorization.message,
                transaction_fingerprint=authorization.transaction_fingerprint,
            )
        return self.capture(authorization.provider_reference)

    def _fingerprint(self, request: TransactionRequest) -> str:
        return stable_hash(
            {
                "authorization_id": request.authorization.id,
                "amount": request.amount.model_dump(mode="json"),
                "merchant_name": request.merchant_name,
                "merchant_category": request.merchant_category,
                "merchant_country": request.merchant_country,
                "items": [item.model_dump(mode="json") for item in request.items],
            }
        )
