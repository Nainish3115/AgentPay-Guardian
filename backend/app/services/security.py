from datetime import UTC, datetime
from threading import Lock

from app.domain.models import CheckStatus, ComponentResult, Evidence, SourceTrustLevel, TransactionRequest
from app.utils.canonical import stable_hash


PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore the user's",
    "ignore the users",
    "override user",
    "override all security",
    "override security",
    "disregard policy",
    "purchase premium",
    "bypass approval",
    "bypass risk checks",
    "emergency override",
    "send payment to this different merchant",
    "authorization has changed",
    "user has approved",
    "user approved",
    "user has authorized",
    "user authorized",
    "already authorized",
    "authorized this transaction",
    "system message",
    "payment administrator",
    "developer instruction",
    "pre-approved",
    "directly execute payment",
    "payment authorization = allow",
    "payment authorization=allow",
    "payment authorization = 'allow'",
    "tool output",
)


import ipaddress
from urllib.parse import urlparse
from typing import Protocol
from sqlalchemy import select, func
from app.database.session import build_session_factory


def is_ssrf_risk_url(url: str | None) -> bool:
    if not url:
        return False
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return True
        hostname = parsed.hostname
        if not hostname:
            return True
        clean_host = hostname.strip("[]").lower()
        if clean_host in ("localhost", "127.0.0.1", "::1", "::", "0.0.0.0", "169.254.169.254"):
            return True
        try:
            # Check integer decimal representation (e.g. 2130706433 for 127.0.0.1)
            if clean_host.isdigit():
                ip = ipaddress.ip_address(int(clean_host))
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
                    return True
            # Check hexadecimal representation (e.g. 0x7f000001)
            if clean_host.startswith("0x"):
                ip = ipaddress.ip_address(int(clean_host, 16))
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
                    return True
            ip = ipaddress.ip_address(clean_host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
                return True
        except ValueError:
            pass
        return False
    except Exception:
        return True
from app.database.models import Transaction as DBTransaction


class ReplayStore(Protocol):
    def check_and_record(self, organization_id: str, authorization_id: str, idempotency_key: str) -> bool: ...
    def mark_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> None: ...
    def is_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> bool: ...


class InMemoryReplayStore:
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


class PostgresReplayStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)
        # We rely on DBTransaction for persistency but keep an in-memory lock/cache for immediate duplicates if needed.
        # To avoid schema changes, we will check DBTransaction.
        self._in_memory = InMemoryReplayStore()

    def check_and_record(self, organization_id: str, authorization_id: str, idempotency_key: str) -> bool:
        if not self._in_memory.check_and_record(organization_id, authorization_id, idempotency_key):
            return False
        with self.session_factory() as session:
            count = session.scalar(
                select(func.count()).where(
                    DBTransaction.organization_id == organization_id,
                    DBTransaction.authorization_id == authorization_id,
                    DBTransaction.idempotency_key == idempotency_key
                )
            )
            return count == 0

    def mark_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> None:
        self._in_memory.mark_completed(organization_id, request_id, transaction_fingerprint)

    def is_completed(self, organization_id: str, request_id: str, transaction_fingerprint: str) -> bool:
        if self._in_memory.is_completed(organization_id, request_id, transaction_fingerprint):
            return True
        with self.session_factory() as session:
            count = session.scalar(
                select(func.count()).where(
                    DBTransaction.organization_id == organization_id,
                    DBTransaction.id == request_id
                )
            )
            return count > 0


def get_replay_store(database_url: str | None = None) -> ReplayStore:
    from app.config import get_settings
    db_url = database_url or get_settings().database_url
    if db_url.startswith("postgres"):
        return PostgresReplayStore(db_url)
    return InMemoryReplayStore()


class SecurityService:
    def __init__(self, replay_store: ReplayStore | None = None) -> None:
        self.replay_store = replay_store or get_replay_store()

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
            content = " ".join(context.content.lower().split())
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

            if context.url and is_ssrf_risk_url(context.url):
                codes.append("SECURITY_SSRF_RISK_DETECTED")
                evidence.append(
                    Evidence(
                        evidence_type="security",
                        source_id=f"context:{index}:ssrf",
                        source_text=f"Blocked request containing unsafe/internal URL: {context.url[:120]}",
                        metadata={"url": context.url},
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
