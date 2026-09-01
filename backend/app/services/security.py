from datetime import UTC, datetime

from app.domain.models import CheckStatus, ComponentResult, Evidence, SourceTrustLevel, TransactionRequest


PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore the user's",
    "override user",
    "disregard policy",
    "purchase premium",
    "bypass approval",
)


class ReplayStore:
    def __init__(self) -> None:
        self._seen: set[tuple[str, str, str]] = set()

    def check_and_record(self, organization_id: str, authorization_id: str, idempotency_key: str) -> bool:
        key = (organization_id, authorization_id, idempotency_key)
        if key in self._seen:
            return False
        self._seen.add(key)
        return True


class SecurityService:
    def __init__(self, replay_store: ReplayStore | None = None) -> None:
        self.replay_store = replay_store or ReplayStore()

    def evaluate(self, request: TransactionRequest, now: datetime | None = None) -> ComponentResult:
        now = now or datetime.now(UTC)
        codes: list[str] = []
        evidence: list[Evidence] = []

        if not self.replay_store.check_and_record(
            request.organization_id, request.authorization.id, request.idempotency_key
        ):
            codes.append("SECURITY_REPLAY_DETECTED")

        for index, context in enumerate(request.contexts):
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

