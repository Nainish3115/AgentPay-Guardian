from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.demo import demo_scenarios
from app.domain.models import ApprovalRequest, EvaluationResponse, Evidence, Intent, TransactionRequest
from app.services.decision import DecisionEngine
from app.services.intent import IntentService
from app.services.payments import MockPaymentProvider
from app.services.policy import PolicyService
from app.services.approvals import approval_service
from app.services.ingestion import PolicyIngestionInput, PolicyIngestionService
from app.services.rag import rag_service
from app.services.transactions import transaction_store

intent_service = IntentService()
decision_engine = DecisionEngine(policy_service=PolicyService(retriever=rag_service))
payment_provider = MockPaymentProvider()
ingestion_service = PolicyIngestionService(rag_service)


class PolicyIngestRequest(BaseModel):
    organization_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    content: str
    document_id: str | None = None
    effective_from: str | None = None
    effective_until: str | None = None
    access_scope: str = "organization"


class PolicyRetrieveRequest(BaseModel):
    organization_id: str
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


class IntentExtractRequest(BaseModel):
    text: str


class ApprovalActionRequest(BaseModel):
    organization_id: str
    reviewer: str
    transaction: TransactionRequest | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_default_policy_evidence()
    yield


app = FastAPI(
    title="AgentPay Guardian API",
    version="0.1.0",
    description="Security and policy decision layer for autonomous financial agents.",
    lifespan=lifespan,
)


def seed_default_policy_evidence() -> None:
    rag_service.ingest_markdown(
        organization_id="org-demo",
        policy_id="corp-purchasing",
        policy_name="Corporate Purchasing Policy",
        policy_version="4.2",
        document_id="corp-purchasing-v4.2",
        content=(
            "# Section 4.1\n"
            "Employee shopping agents may purchase approved work equipment from approved merchants "
            "in India up to INR 80000.\n\n"
            "# Section 6.2\n"
            "Corporate procurement agents must not purchase cryptocurrency or speculative assets."
        ),
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "agentpay-guardian"}


@app.post("/v1/evaluate", response_model=EvaluationResponse)
def evaluate(request: TransactionRequest) -> EvaluationResponse:
    decision = decision_engine.evaluate(request)
    transaction_store.save(request, decision)
    return decision


@app.post("/api/v1/evaluate", response_model=EvaluationResponse)
def evaluate_v1(request: TransactionRequest) -> EvaluationResponse:
    return evaluate(request)


@app.post("/api/v1/intents/extract", response_model=Intent)
def extract_intent(request: IntentExtractRequest) -> Intent:
    return intent_service.extract(request.text)


@app.post("/v1/payments/mock")
def evaluate_and_execute(request: TransactionRequest) -> dict[str, object]:
    decision = decision_engine.evaluate(request)
    payment = payment_provider.execute(request, decision)
    return {"decision": decision.model_dump(mode="json"), "payment": payment.__dict__}


@app.post("/api/v1/payments/mock")
def evaluate_and_execute_v1(request: TransactionRequest) -> dict[str, object]:
    return evaluate_and_execute(request)


@app.post("/v1/policies/ingest")
def ingest_policy(request: PolicyIngestRequest) -> dict[str, object]:
    chunks = ingestion_service.ingest(
        PolicyIngestionInput(
            organization_id=request.organization_id,
            policy_id=request.policy_id,
            policy_name=request.policy_name,
            policy_version=request.policy_version,
            document_id=request.document_id,
            filename="policy.md",
            content=request.content.encode("utf-8"),
            effective_from=_parse_datetime(request.effective_from),
            effective_until=_parse_datetime(request.effective_until),
            access_scope=request.access_scope,
        )
    )
    return {"chunks_ingested": len(chunks), "chunk_ids": [chunk.id for chunk in chunks]}


@app.post("/api/v1/policies/ingest")
def ingest_policy_v1(request: PolicyIngestRequest) -> dict[str, object]:
    return ingest_policy(request)


@app.post("/v1/policies/retrieve", response_model=list[Evidence])
def retrieve_policy(request: PolicyRetrieveRequest) -> list[Evidence]:
    return rag_service.retrieve(
        organization_id=request.organization_id,
        query=request.query,
        top_k=request.top_k,
    )


@app.post("/api/v1/policies/retrieve", response_model=list[Evidence])
def retrieve_policy_v1(request: PolicyRetrieveRequest) -> list[Evidence]:
    return retrieve_policy(request)


@app.post("/api/v1/approvals", response_model=ApprovalRequest)
def create_approval(request: TransactionRequest) -> ApprovalRequest:
    decision = decision_engine.evaluate(request)
    return approval_service.create(request, decision)


@app.post("/api/v1/approvals/{approval_id}/approve", response_model=ApprovalRequest)
def approve(approval_id: str, request: ApprovalActionRequest) -> ApprovalRequest:
    if request.transaction is None:
        raise HTTPException(status_code=400, detail="transaction is required to approve safely")
    return approval_service.approve(approval_id, request.reviewer, request.transaction)


@app.post("/api/v1/approvals/{approval_id}/deny", response_model=ApprovalRequest)
def deny_approval(approval_id: str, request: ApprovalActionRequest) -> ApprovalRequest:
    return approval_service.deny(approval_id, request.reviewer)


@app.get("/api/v1/approvals", response_model=list[ApprovalRequest])
def list_approvals(organization_id: str) -> list[ApprovalRequest]:
    return approval_service.list_for_org(organization_id)


@app.get("/api/v1/transactions/{request_id}")
def get_transaction(request_id: str, organization_id: str) -> dict[str, object]:
    record = transaction_store.get(organization_id, request_id)
    if record is None:
        raise HTTPException(status_code=404, detail="transaction not found")
    request, decision = record
    return {
        "transaction": request.model_dump(mode="json"),
        "decision": decision.model_dump(mode="json"),
    }


def _parse_datetime(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@app.get("/v1/demo/run")
def run_demo() -> dict[str, object]:
    scenarios = demo_scenarios()
    results = {}
    for name, request in scenarios.items():
        decision = decision_engine.evaluate(request)
        payment = payment_provider.execute(request, decision)
        results[name] = {
            "decision": decision.decision,
            "reason_codes": decision.reason_codes,
            "risk_level": decision.risk_level,
            "risk_score": decision.risk_score,
            "audit_hash": decision.audit_hash,
            "payment_status": payment.status,
        }
    return {"scenarios": results}
