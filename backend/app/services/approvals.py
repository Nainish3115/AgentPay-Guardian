from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import ApprovalRecord as DBApproval
from app.database.session import build_session_factory
from app.domain.models import ApprovalRequest, ApprovalStatus, EvaluationResponse, TransactionRequest
from app.utils.canonical import stable_hash


class ApprovalStore(Protocol):
    def save(self, approval: ApprovalRequest) -> None: ...
    def get(self, approval_id: str) -> ApprovalRequest | None: ...
    def list_for_org(self, organization_id: str) -> list[ApprovalRequest]: ...


from threading import Lock


class InMemoryApprovalStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._requests: dict[str, ApprovalRequest] = {}

    def save(self, approval: ApprovalRequest) -> None:
        with self._lock:
            self._requests[approval.id] = approval

    def get(self, approval_id: str) -> ApprovalRequest | None:
        with self._lock:
            return self._requests.get(approval_id)

    def list_for_org(self, organization_id: str) -> list[ApprovalRequest]:
        with self._lock:
            return [app for app in self._requests.values() if app.organization_id == organization_id]


class PostgresApprovalStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)

    def save(self, approval: ApprovalRequest) -> None:
        with self.session_factory() as session:
            db_app = session.scalar(select(DBApproval).where(DBApproval.id == approval.id))
            if not db_app:
                db_app = DBApproval(
                    id=approval.id,
                    transaction_id=approval.transaction_request_id,
                    organization_id=approval.organization_id,
                    required_reason=approval.required_reason,
                    frozen_transaction_hash=approval.frozen_transaction_hash,
                )
                session.add(db_app)
            db_app.status = approval.status.value
            db_app.resolved_at = approval.resolved_at
            db_app.resolved_by = approval.resolved_by
            db_app.reviewer_decision = approval.reviewer_decision
            db_app.payload = approval.model_dump(mode="json")
            session.commit()

    def get(self, approval_id: str) -> ApprovalRequest | None:
        with self.session_factory() as session:
            db_app = session.scalar(select(DBApproval).where(DBApproval.id == approval_id))
            if not db_app:
                return None
            return ApprovalRequest(**db_app.payload)

    def list_for_org(self, organization_id: str) -> list[ApprovalRequest]:
        with self.session_factory() as session:
            results = session.scalars(
                select(DBApproval).where(DBApproval.organization_id == organization_id).order_by(DBApproval.requested_at.desc())
            ).all()
            return [ApprovalRequest(**db_app.payload) for db_app in results]


class ApprovalService:
    def __init__(self, store: ApprovalStore, ttl_minutes: int = 30) -> None:
        self._action_lock = Lock()
        self.store = store
        self.ttl = timedelta(minutes=ttl_minutes)

    def create(self, transaction: TransactionRequest, decision: EvaluationResponse) -> ApprovalRequest:
        approval = ApprovalRequest(
            transaction_request_id=transaction.request_id,
            organization_id=transaction.organization_id,
            required_reason=", ".join(decision.reason_codes),
            frozen_transaction_hash=self.transaction_hash(transaction),
            evidence=decision.evidence,
        )
        self.store.save(approval)
        return approval

    def approve(self, approval_id: str, reviewer: str, transaction: TransactionRequest) -> ApprovalRequest:
        with self._action_lock:
            approval = self._get_pending(approval_id)
            if datetime.now(UTC) - approval.requested_at > self.ttl:
                approval.status = ApprovalStatus.expired
                approval.resolved_at = datetime.now(UTC)
                self.store.save(approval)
                return approval
            if approval.frozen_transaction_hash != self.transaction_hash(transaction):
                approval.status = ApprovalStatus.cancelled
                approval.resolved_at = datetime.now(UTC)
                approval.reviewer_decision = "TRANSACTION_CHANGED"
                self.store.save(approval)
                return approval
            approval.status = ApprovalStatus.approved
            approval.resolved_by = reviewer
            approval.resolved_at = datetime.now(UTC)
            approval.reviewer_decision = "APPROVED"
            self.store.save(approval)
            return approval

    def deny(self, approval_id: str, reviewer: str) -> ApprovalRequest:
        with self._action_lock:
            approval = self._get_pending(approval_id)
            approval.status = ApprovalStatus.denied
            approval.resolved_by = reviewer
            approval.resolved_at = datetime.now(UTC)
            approval.reviewer_decision = "DENIED"
            self.store.save(approval)
            return approval

    def get(self, approval_id: str, organization_id: str) -> ApprovalRequest | None:
        approval = self.store.get(approval_id)
        if approval is None or approval.organization_id != organization_id:
            return None
        return approval

    def list_for_org(self, organization_id: str) -> list[ApprovalRequest]:
        return self.store.list_for_org(organization_id)

    def transaction_hash(self, transaction: TransactionRequest) -> str:
        return stable_hash(
            {
                "request_id": transaction.request_id,
                "authorization_id": transaction.authorization.id,
                "amount": transaction.amount.model_dump(mode="json"),
                "merchant_name": transaction.merchant_name,
                "merchant_category": transaction.merchant_category,
                "merchant_country": transaction.merchant_country,
                "items": [item.model_dump(mode="json") for item in transaction.items],
                "intent_hash": transaction.intent_hash,
            }
        )

    def _get_pending(self, approval_id: str) -> ApprovalRequest:
        approval = self.store.get(approval_id)
        if not approval:
            raise ValueError("Approval not found")
        if approval.status != ApprovalStatus.pending:
            raise ValueError(f"Approval cannot be transitioned from status: {approval.status.value}")
        return approval


def get_approval_service(database_url: str | None = None) -> ApprovalService:
    from app.config import get_settings
    db_url = database_url or get_settings().database_url
    if db_url.startswith("postgres"):
        store = PostgresApprovalStore(db_url)
    else:
        store = InMemoryApprovalStore()
    return ApprovalService(store)

approval_service = get_approval_service()
