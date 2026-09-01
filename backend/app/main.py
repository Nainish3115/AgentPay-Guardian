from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.demo import demo_scenarios
from app.domain.models import EvaluationResponse, Evidence, TransactionRequest
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider
from app.services.rag import rag_service

app = FastAPI(
    title="AgentPay Guardian API",
    version="0.1.0",
    description="Security and policy decision layer for autonomous financial agents.",
)

decision_engine = DecisionEngine()
payment_provider = MockPaymentProvider()


class PolicyIngestRequest(BaseModel):
    organization_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    content: str


class PolicyRetrieveRequest(BaseModel):
    organization_id: str
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "agentpay-guardian"}


@app.post("/v1/evaluate", response_model=EvaluationResponse)
def evaluate(request: TransactionRequest) -> EvaluationResponse:
    return decision_engine.evaluate(request)


@app.post("/v1/payments/mock")
def evaluate_and_execute(request: TransactionRequest) -> dict[str, object]:
    decision = decision_engine.evaluate(request)
    payment = payment_provider.execute(request, decision)
    return {"decision": decision.model_dump(mode="json"), "payment": payment.__dict__}


@app.post("/v1/policies/ingest")
def ingest_policy(request: PolicyIngestRequest) -> dict[str, object]:
    chunks = rag_service.ingest_markdown(
        organization_id=request.organization_id,
        policy_id=request.policy_id,
        policy_name=request.policy_name,
        policy_version=request.policy_version,
        content=request.content,
    )
    return {"chunks_ingested": len(chunks), "chunk_ids": [chunk.id for chunk in chunks]}


@app.post("/v1/policies/retrieve", response_model=list[Evidence])
def retrieve_policy(request: PolicyRetrieveRequest) -> list[Evidence]:
    return rag_service.retrieve(
        organization_id=request.organization_id,
        query=request.query,
        top_k=request.top_k,
    )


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
