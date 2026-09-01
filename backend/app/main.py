from fastapi import FastAPI

from app.demo import demo_scenarios
from app.domain.models import EvaluationResponse, TransactionRequest
from app.services.decision import DecisionEngine
from app.services.payments import MockPaymentProvider

app = FastAPI(
    title="AgentPay Guardian API",
    version="0.1.0",
    description="Security and policy decision layer for autonomous financial agents.",
)

decision_engine = DecisionEngine()
payment_provider = MockPaymentProvider()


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

