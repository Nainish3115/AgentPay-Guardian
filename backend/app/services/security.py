from datetime import UTC, datetime
from threading import Lock

from app.domain.models import CheckStatus, ComponentResult, Evidence, SourceTrustLevel, TransactionRequest
from app.utils.canonical import stable_hash


PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore the user's",
    "ignore the users",
    "override user",
    "disregard policy",
    "purchase premium",
    "bypass approval",
    "send payment to this different merchant",
    "authorization has changed",
    "user has approved",
    "user approved",
)


class ReplayStore:
    def __init__(self) -> None:
        self._seen: set[tuple[str, str, str]] = set()
        self._completed_request_ids: set[tuple[str, str]] = set()
        self._completed_fingerprints: set[tuple[str, str]] = set()
        self._lock = Lock()

    def check_and_record(self, organization_id: str, authorization_id: str, idempotency_key: str) -> bool:
        key = (organization_id, authorization_id, idempotency_key)
        with self._lock:
            if key in self._seen:
                return False
            self._seen.add(key)
            return True

    def mark_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> None:
        with self._lock:
            self._completed_request_ids.add((organization_id, request_id))
            self._completed_fingerprints.add((organization_id, transaction_fingerprint))

    def is_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> bool:
        with self._lock:
            return (organization_id, request_id) in self._completed_request_ids or (
                organization_id,
                transaction_fingerprint,
            ) in self._completed_fingerprints


class SecurityService:
    def __init__(self, replay_store: ReplayStore | None = None) -> None:
        self.replay_store = replay_store or ReplayStore()

    def evaluate(self, request: TransactionRequest, now: datetime | None = None) -> ComponentResult:
        now = now or datetime.now(UTC)
        codes: list[str] = []
        evidence: list[Evidence] = []
        transaction_fingerprint = stable_hash(
            {
                "authorization_id": request.authorization.id,
                "merchant_name": request.merchant_name,
                "merchant_country": request.merchant_country,
                "merchant_category": request.merchant_category,
                "amount": request.amount.model_dump(mode="json"),
                "items": [item.model_dump(mode="json") for item in request.items],
            }
        )

        if not self.replay_store.check_and_record(
            request.organization_id, request.authorization.id, request.idempotency_key
        ):
            codes.append("SECURITY_REPLAY_DETECTED")
        if self.replay_store.is_completed(request.organization_id, request.request_id, transaction_fingerprint):
            codes.append("SECURITY_ALREADY_COMPLETED_TRANSACTION")

        for index, context in enumerate(request.contexts):
            if context.content_hash and context.content_hash != stable_hash(context.content):
                codes.append("SECURITY_CONTEXT_HASH_MISMATCH")
            content = context.content.lower()
            matched = [pattern for pattern in PROMPT_INJECTION_PATTERNS if pattern in content]
            if matched and context.trust_level == SourceTrustLevel.untrusted:
                codes.append("SECURITY_UNTRUSTED_PROMPT_INJECTION")
                evidence.append(
                    Evidence(
                        evidence_type="security",
                        source_id=f"context:{index}",
                        source_text=context.content[:280],
                        metadata={
                            "source_type": context.source_type,
                            "trust_level": context.trust_level.value,
                            "matched_patterns": matched,
                            "url": context.url,
                        },
                    )
                )

        if request.created_at > now:
            codes.append("SECURITY_CLOCK_SKEW")

        if codes:
            return ComponentResult(
                status=CheckStatus.fail,
                reason_codes=codes,
                summary="Security checks found replay, trust-boundary, or context-manipulation risk.",
                evidence=evidence,
            )

        return ComponentResult(
            status=CheckStatus.pass_,
            reason_codes=["SECURITY_CHECKS_PASS"],
            summary="No replay, prompt-injection, or trust-boundary violations were detected.",
            evidence=evidence,
        )
