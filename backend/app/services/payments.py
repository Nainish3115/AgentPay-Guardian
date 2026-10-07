from dataclasses import dataclass
from enum import StrEnum
from threading import RLock
from uuid import uuid4

from app.domain.models import Decision, EvaluationResponse, TransactionRequest
from app.utils.canonical import stable_hash


class PaymentLifecycleState(StrEnum):
    CREATED = "CREATED"
    AUTHORIZED = "AUTHORIZED"
    CAPTURED = "CAPTURED"
    REFUNDED = "REFUNDED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class PaymentResult:
    status: str
    provider_reference: str | None
    message: str
    transaction_fingerprint: str | None = None


class MockPaymentProvider:
    def __init__(self) -> None:
        self._lock = RLock()
        self._authorizations: dict[str, PaymentResult] = {}
        self._captures: dict[str, PaymentResult] = {}
        self._refunds: dict[str, PaymentResult] = {}
        # Track executed fingerprints to prevent concurrent double-execution
        self._executed_fingerprints: dict[str, PaymentResult] = {}

    def authorize(self, request: TransactionRequest, decision: EvaluationResponse) -> PaymentResult:
        fingerprint = self._fingerprint(request)
        if decision.decision != Decision.allow:
            return PaymentResult(
                status="NOT_AUTHORIZED",
                provider_reference=None,
                message="Guardian decision was not ALLOW.",
                transaction_fingerprint=fingerprint,
            )
        reference = f"mockauth_{uuid4()}"
        result = PaymentResult(
            status="AUTHORIZED",
            provider_reference=reference,
            message="Mock payment authorized.",
            transaction_fingerprint=fingerprint,
        )
        with self._lock:
            self._authorizations[reference] = result
        return result

    def capture(self, provider_reference: str) -> PaymentResult:
        with self._lock:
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
        with self._lock:
            # Capture reference must exist in successful captures
            is_valid_capture = any(
                cap.provider_reference == capture_reference for cap in self._captures.values()
            )
            if not is_valid_capture and capture_reference not in self._refunds:
                return PaymentResult(
                    status="FAILED",
                    provider_reference=None,
                    message="Cannot refund uncaptured payment.",
                )
            if capture_reference in self._refunds:
                return PaymentResult(
                    status="DUPLICATE",
                    provider_reference=capture_reference,
                    message="Refund already processed.",
                )
            result = PaymentResult(
                status="REFUNDED",
                provider_reference=f"mockrefund_{uuid4()}",
                message="Mock refund processed.",
            )
            self._refunds[capture_reference] = result
            return result

    def execute(self, request: TransactionRequest, decision: EvaluationResponse) -> PaymentResult:
        fingerprint = self._fingerprint(request)
        with self._lock:
            # Check if this exact transaction fingerprint was already executed successfully
            if fingerprint in self._executed_fingerprints:
                existing = self._executed_fingerprints[fingerprint]
                return PaymentResult(
                    status="DUPLICATE",
                    provider_reference=existing.provider_reference,
                    message="Transaction already executed.",
                    transaction_fingerprint=fingerprint,
                )

            authorization = self.authorize(request, decision)
            if authorization.status != "AUTHORIZED" or authorization.provider_reference is None:
                return PaymentResult(
                    status="NOT_EXECUTED",
                    provider_reference=None,
                    message=authorization.message,
                    transaction_fingerprint=authorization.transaction_fingerprint,
                )
            capture_result = self.capture(authorization.provider_reference)
            if capture_result.status == "SUCCESS":
                self._executed_fingerprints[fingerprint] = capture_result
            return capture_result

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
