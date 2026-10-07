from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import DecisionRecord as DBDecision
from app.database.models import Transaction as DBTransaction
from app.database.session import build_session_factory
from app.domain.models import EvaluationResponse, TransactionRequest


class TransactionStore(Protocol):
    def save(self, request: TransactionRequest, decision: EvaluationResponse) -> None: ...
    def get(self, organization_id: str, request_id: str) -> tuple[TransactionRequest, EvaluationResponse] | None: ...
    def list_for_org(self, organization_id: str) -> list[tuple[TransactionRequest, EvaluationResponse]]: ...


class InMemoryTransactionStore:
    def __init__(self) -> None:
        self._records: dict[str, tuple[TransactionRequest, EvaluationResponse]] = {}

    def save(self, request: TransactionRequest, decision: EvaluationResponse) -> None:
        self._records[request.request_id] = (request, decision)

    def get(self, organization_id: str, request_id: str) -> tuple[TransactionRequest, EvaluationResponse] | None:
        record = self._records.get(request_id)
        if record is None:
            return None
        request, decision = record
        if request.organization_id != organization_id:
            return None
        return request, decision

    def list_for_org(self, organization_id: str) -> list[tuple[TransactionRequest, EvaluationResponse]]:
        return [
            (req, dec)
            for req, dec in self._records.values()
            if req.organization_id == organization_id
        ]


class PostgresTransactionStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)

    def save(self, request: TransactionRequest, decision: EvaluationResponse) -> None:
        with self.session_factory() as session:
            db_txn = DBTransaction(
                id=request.request_id,
                organization_id=request.organization_id,
                user_id=request.user.id,
                agent_id=request.agent.id,
                authorization_id=request.authorization.id,
                amount=request.amount.amount,
                currency=request.amount.currency,
                category=request.merchant_category,
                status="COMPLETED",
                idempotency_key=request.idempotency_key,
                external_reference=request.external_reference,
                payload=request.model_dump(mode="json"),
            )
            db_dec = DBDecision(
                transaction_id=request.request_id,
                decision=decision.decision,
                decision_version=decision.decision_version,
                reason_code=",".join(decision.reason_codes),
                summary=decision.summary,
                confidence=decision.confidence,
                payload=decision.model_dump(mode="json"),
            )
            session.add(db_txn)
            session.add(db_dec)
            session.commit()

    def get(self, organization_id: str, request_id: str) -> tuple[TransactionRequest, EvaluationResponse] | None:
        with self.session_factory() as session:
            txn = session.scalar(select(DBTransaction).where(DBTransaction.id == request_id, DBTransaction.organization_id == organization_id))
            if not txn:
                return None
            dec = session.scalar(select(DBDecision).where(DBDecision.transaction_id == request_id))
            if not dec:
                return None
            return TransactionRequest(**txn.payload), EvaluationResponse(**dec.payload)

    def list_for_org(self, organization_id: str) -> list[tuple[TransactionRequest, EvaluationResponse]]:
        with self.session_factory() as session:
            results = session.execute(
                select(DBTransaction, DBDecision)
                .join(DBDecision, DBTransaction.id == DBDecision.transaction_id)
                .where(DBTransaction.organization_id == organization_id)
                .order_by(DBTransaction.created_at.desc())
            ).all()
            return [
                (TransactionRequest(**txn.payload), EvaluationResponse(**dec.payload))
                for txn, dec in results
            ]


def get_transaction_store(database_url: str | None = None) -> TransactionStore:
    from app.config import get_settings
    db_url = database_url or get_settings().database_url
    if db_url.startswith("postgres"):
        return PostgresTransactionStore(db_url)
    return InMemoryTransactionStore()

transaction_store = get_transaction_store()
