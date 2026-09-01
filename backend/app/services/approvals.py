from datetime import UTC, datetime, timedelta

from app.domain.models import ApprovalRequest, ApprovalStatus, EvaluationResponse, TransactionRequest
from app.utils.canonical import stable_hash


class ApprovalService:
    def __init__(self, ttl_minutes: int = 30) -> None:
        self.ttl = timedelta(minutes=ttl_minutes)
        self._requests: dict[str, ApprovalRequest] = {}

    def create(self, transaction: TransactionRequest, decision: EvaluationResponse) -> ApprovalRequest:
        approval = ApprovalRequest(
            transaction_request_id=transaction.request_id,
            organization_id=transaction.organization_id,
            required_reason=", ".join(decision.reason_codes),
            frozen_transaction_hash=self.transaction_hash(transaction),
            evidence=decision.evidence,
        )
        self._requests[approval.id] = approval
        return approval

    def approve(self, approval_id: str, reviewer: str, transaction: TransactionRequest) -> ApprovalRequest:
        approval = self._get_pending(approval_id)
        if datetime.now(UTC) - approval.requested_at > self.ttl:
            approval.status = ApprovalStatus.expired
            approval.resolved_at = datetime.now(UTC)
            return approval
        if approval.frozen_transaction_hash != self.transaction_hash(transaction):
            approval.status = ApprovalStatus.cancelled
            approval.resolved_at = datetime.now(UTC)
            approval.reviewer_decision = "TRANSACTION_CHANGED"
            return approval
        approval.status = ApprovalStatus.approved
        approval.resolved_by = reviewer
        approval.resolved_at = datetime.now(UTC)
        approval.reviewer_decision = "APPROVED"
        return approval

    def deny(self, approval_id: str, reviewer: str) -> ApprovalRequest:
        approval = self._get_pending(approval_id)
        approval.status = ApprovalStatus.denied
        approval.resolved_by = reviewer
        approval.resolved_at = datetime.now(UTC)
        approval.reviewer_decision = "DENIED"
        return approval

    def get(self, approval_id: str, organization_id: str) -> ApprovalRequest | None:
        approval = self._requests.get(approval_id)
        if approval is None or approval.organization_id != organization_id:
            return None
        return approval

    def list_for_org(self, organization_id: str) -> list[ApprovalRequest]:
        return [approval for approval in self._requests.values() if approval.organization_id == organization_id]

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
        approval = self._requests[approval_id]
        if approval.status != ApprovalStatus.pending:
            return approval
        return approval


approval_service = ApprovalService()
