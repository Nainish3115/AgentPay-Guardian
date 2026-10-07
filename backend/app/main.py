from datetime import datetime
from contextlib import asynccontextmanager
from typing import Any, Annotated

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from app.demo import demo_scenarios
from app.domain.models import ApprovalRequest, EvaluationResponse, Evidence, Intent, TransactionRequest
from app.services.audit import audit_log
from app.services.decision import DecisionEngine
from app.services.intent import IntentService
from app.services.payments import MockPaymentProvider
from app.services.approvals import approval_service
from app.services.ingestion import PolicyIngestionInput, PolicyIngestionService
from app.services.rag import rag_service
from app.services.transactions import transaction_store
from app.services.policy import get_policy_service
from app.services.auth import AuthUser, Role, get_current_user, RequireRole, create_access_token, user_store

intent_service = IntentService()
decision_engine = DecisionEngine(policy_service=get_policy_service(retriever=rag_service), audit=audit_log)
payment_provider = MockPaymentProvider()
ingestion_service = PolicyIngestionService(rag_service)


class PolicyIngestRequest(BaseModel):
    organization_id: str | None = None
    policy_id: str
    policy_name: str
    policy_version: str
    content: str
    document_id: str | None = None
    effective_from: str | None = None
    effective_until: str | None = None
    access_scope: str = "organization"


class PolicyRetrieveRequest(BaseModel):
    organization_id: str | None = None
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


class IntentExtractRequest(BaseModel):
    text: str


class ApprovalActionRequest(BaseModel):
    organization_id: str | None = None
    reviewer: str
    transaction: TransactionRequest | None = None


class Token(BaseModel):
    access_token: str
    token_type: str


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from uuid import uuid4
import time
from fastapi import Request
from fastapi.responses import JSONResponse
from app.utils.logger import get_logger, log_event, request_id_ctx_var
import logging
from sqlalchemy.exc import SQLAlchemyError

api_logger = get_logger("agentpay.api")

@app.middleware("http")
async def request_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID", str(uuid4()))
    request_id_ctx_var.set(req_id)
    
    start_time = time.perf_counter()
    try:
        response = await call_next(request)
        process_time = (time.perf_counter() - start_time) * 1000
        response.headers["X-Request-ID"] = req_id
        
        # Don't log health spam
        if request.url.path not in ("/health", "/ready"):
            log_event(api_logger, logging.INFO, "API Request Completed", 
                      endpoint=request.url.path, method=request.method,
                      status_code=response.status_code, latency_ms=process_time)
        return response
    except Exception as exc:
        process_time = (time.perf_counter() - start_time) * 1000
        log_event(api_logger, logging.ERROR, "API Request Failed", 
                  endpoint=request.url.path, method=request.method,
                  latency_ms=process_time, error=str(exc), exc_info=True)
        raise

from fastapi.exceptions import RequestValidationError

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = request_id_ctx_var.get() or "unknown"
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred.", "request_id": req_id}}
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    req_id = request_id_ctx_var.get() or "unknown"
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={"error": {"code": "HTTP_ERROR", "message": exc.detail, "request_id": req_id}}
    )

from starlette.exceptions import HTTPException as StarletteHTTPException

@app.exception_handler(StarletteHTTPException)
async def starlette_http_exception_handler(request: Request, exc: StarletteHTTPException):
    req_id = request_id_ctx_var.get() or "unknown"
    return JSONResponse(
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None),
        content={"error": {"code": "HTTP_ERROR", "message": exc.detail, "request_id": req_id}}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    req_id = request_id_ctx_var.get() or "unknown"
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": "Invalid request payload", "details": exc.errors(), "request_id": req_id}}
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

@app.get("/ready")
def ready() -> dict[str, str]:
    from app.config import get_settings
    db_url = get_settings().database_url
    if db_url.startswith("postgres"):
        try:
            from sqlalchemy import create_engine, text
            engine = create_engine(db_url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ready"}


@app.post("/api/v1/auth/token", response_model=Token)
def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    user = user_store.authenticate(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user.user_id, "org": user.organization_id, "role": user.role.value}
    )
    return Token(access_token=access_token, token_type="bearer")


from app.services.rate_limiter import evaluate_rate_limiter

@app.post("/v1/evaluate", response_model=EvaluationResponse)
def evaluate(request: TransactionRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> EvaluationResponse:
    evaluate_rate_limiter.check(user.organization_id)
    request.organization_id = user.organization_id
    
    start_t = time.perf_counter()
    decision = decision_engine.evaluate(request)
    decision_ms = (time.perf_counter() - start_t) * 1000
    
    log_event(api_logger, logging.INFO, "Decision Engine Evaluated", 
              decision=decision.decision, risk_level=decision.risk_level, 
              latency_ms=decision_ms, transaction_id=request.request_id)
              
    transaction_store.save(request, decision)
    return decision


@app.post("/api/v1/evaluate", response_model=EvaluationResponse)
def evaluate_v1(request: TransactionRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> EvaluationResponse:
    return evaluate(request, user)


@app.post("/api/v1/intents/extract", response_model=Intent)
def extract_intent(request: IntentExtractRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> Intent:
    return intent_service.extract(request.text)


@app.post("/v1/payments/mock")
def evaluate_and_execute(request: TransactionRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> dict[str, object]:
    request.organization_id = user.organization_id
    decision = decision_engine.evaluate(request)
    payment = payment_provider.execute(request, decision)
    if payment.status in ("SUCCESS", "DUPLICATE"):
        transaction_store.save(request, decision)
        if hasattr(decision_engine.security_service.replay_store, "mark_completed"):
            decision_engine.security_service.replay_store.mark_completed(
                user.organization_id, request.request_id, payment.transaction_fingerprint or ""
            )
    return {"decision": decision.model_dump(mode="json"), "payment": payment.__dict__}


@app.post("/api/v1/payments/mock")
def evaluate_and_execute_v1(request: TransactionRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> dict[str, object]:
    return evaluate_and_execute(request, user)


@app.post("/v1/policies/ingest")
def ingest_policy(request: PolicyIngestRequest, user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.SECURITY_ANALYST]))]) -> dict[str, object]:
    chunks = ingestion_service.ingest(
        PolicyIngestionInput(
            organization_id=user.organization_id,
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
def ingest_policy_v1(request: PolicyIngestRequest, user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.SECURITY_ANALYST]))]) -> dict[str, object]:
    return ingest_policy(request, user)


@app.post("/v1/policies/retrieve", response_model=list[Evidence])
def retrieve_policy(request: PolicyRetrieveRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> list[Evidence]:
    return rag_service.retrieve(
        organization_id=user.organization_id,
        query=request.query,
        top_k=request.top_k,
    )


@app.post("/api/v1/policies/retrieve", response_model=list[Evidence])
def retrieve_policy_v1(request: PolicyRetrieveRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> list[Evidence]:
    return retrieve_policy(request, user)


@app.post("/api/v1/approvals", response_model=ApprovalRequest)
def create_approval(request: TransactionRequest, user: Annotated[AuthUser, Depends(get_current_user)]) -> ApprovalRequest:
    request.organization_id = user.organization_id
    decision = decision_engine.evaluate(request)
    return approval_service.create(request, decision)


@app.post("/api/v1/approvals/{approval_id}/approve", response_model=ApprovalRequest)
def approve(approval_id: str, request: ApprovalActionRequest, user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.APPROVER]))]) -> ApprovalRequest:
    # check that approval belongs to org
    appr = approval_service.get(approval_id, user.organization_id)
    if not appr:
         raise HTTPException(status_code=404, detail="approval not found")
         
    if request.transaction is None:
        raise HTTPException(status_code=400, detail="transaction is required to approve safely")
    
    request.transaction.organization_id = user.organization_id
    try:
        return approval_service.approve(approval_id, user.user_id, request.transaction)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@app.post("/api/v1/approvals/{approval_id}/deny", response_model=ApprovalRequest)
def deny_approval(approval_id: str, request: ApprovalActionRequest, user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.APPROVER]))]) -> ApprovalRequest:
    appr = approval_service.get(approval_id, user.organization_id)
    if not appr:
         raise HTTPException(status_code=404, detail="approval not found")
    try:
        return approval_service.deny(approval_id, user.user_id)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@app.get("/api/v1/approvals", response_model=list[ApprovalRequest])
def list_approvals(user: Annotated[AuthUser, Depends(get_current_user)], organization_id: str | None = None) -> list[ApprovalRequest]:
    return approval_service.list_for_org(user.organization_id)


@app.get("/api/v1/transactions/{request_id}")
def get_transaction(request_id: str, user: Annotated[AuthUser, Depends(get_current_user)], organization_id: str | None = None) -> dict[str, object]:
    record = transaction_store.get(user.organization_id, request_id)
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
def run_demo(user: Annotated[AuthUser, Depends(get_current_user)]) -> dict[str, object]:
    scenarios = demo_scenarios()
    results = {}
    for name, request in scenarios.items():
        request.organization_id = user.organization_id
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


@app.get("/api/v1/transactions")
def list_transactions(user: Annotated[AuthUser, Depends(get_current_user)], organization_id: str | None = None) -> list[dict[str, Any]]:
    """List all transactions for an organization."""
    records = transaction_store.list_for_org(user.organization_id)
    return [
        {
            "transaction": request.model_dump(mode="json"),
            "decision": decision.model_dump(mode="json"),
        }
        for request, decision in records
    ]


@app.get("/api/v1/audit")
def get_audit_trail(user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.SECURITY_ANALYST]))], organization_id: str | None = None) -> dict[str, Any]:
    """Return audit events and chain verification status for an organization."""
    events = audit_log.events(user.organization_id)
    verified = audit_log.verify_chain(user.organization_id)
    return {
        "organization_id": user.organization_id,
        "chain_verified": verified,
        "event_count": len(events),
        "events": [
            {
                "event_type": e.event_type,
                "entity_type": e.entity_type,
                "entity_id": e.entity_id,
                "event_hash": e.event_hash,
                "previous_event_hash": e.previous_event_hash,
                "payload_hash": e.payload_hash,
                "timestamp": e.timestamp.isoformat(),
            }
            for e in events
        ],
    }


@app.get("/api/v1/metrics")
def get_metrics(user: Annotated[AuthUser, Depends(get_current_user)], organization_id: str | None = None) -> dict[str, Any]:
    """Return aggregated dashboard metrics for an organization."""
    records = transaction_store.list_for_org(user.organization_id)
    approvals = approval_service.list_for_org(user.organization_id)

    total = len(records)
    allowed = sum(1 for _, d in records if d.decision == "ALLOW")
    denied = sum(1 for _, d in records if d.decision == "DENY")
    human_approval = sum(1 for _, d in records if d.decision == "HUMAN_APPROVAL_REQUIRED")
    security_events = sum(
        1 for _, d in records
        if any(code.startswith("SECURITY_") for code in d.reason_codes)
    )
    high_risk = sum(
        1 for _, d in records
        if d.risk_level in ("HIGH", "CRITICAL")
    )
    pending_approvals = sum(1 for a in approvals if a.status == "PENDING")

    return {
        "organization_id": user.organization_id,
        "total_evaluated": total,
        "allowed": allowed,
        "denied": denied,
        "human_approval_required": human_approval,
        "security_events": security_events,
        "high_risk_transactions": high_risk,
        "pending_approvals": pending_approvals,
    }


@app.get("/api/v1/policies")
def list_policies(user: Annotated[AuthUser, Depends(get_current_user)], organization_id: str | None = None) -> dict[str, Any]:
    """List all unique policies ingested for an organization."""
    chunks = rag_service.list_chunks(user.organization_id)
    seen: dict[str, dict[str, Any]] = {}
    for chunk in chunks:
        key = f"{chunk.policy_id}:{chunk.policy_version}"
        if key not in seen:
            seen[key] = {
                "policy_id": chunk.policy_id,
                "policy_name": chunk.policy_name,
                "policy_version": chunk.policy_version,
                "document_id": chunk.document_id,
                "access_scope": chunk.access_scope,
                "effective_from": chunk.effective_from.isoformat() if chunk.effective_from else None,
                "effective_until": chunk.effective_until.isoformat() if chunk.effective_until else None,
                "chunk_count": 0,
                "chunks": [],
            }
        seen[key]["chunk_count"] += 1
        seen[key]["chunks"].append({
            "id": chunk.id,
            "section": chunk.section,
            "text": chunk.text,
        })
    return {
        "organization_id": user.organization_id,
        "policy_count": len(seen),
        "policies": list(seen.values()),
    }


@app.get("/api/v1/observability/summary")
def get_observability_summary(user: Annotated[AuthUser, Depends(RequireRole([Role.ADMIN, Role.SECURITY_ANALYST]))], organization_id: str | None = None) -> dict[str, Any]:
    records = transaction_store.list_for_org(user.organization_id)
    events = audit_log.events(user.organization_id)
    
    total_decisions = len(records)
    allow = sum(1 for _, d in records if d.decision == "ALLOW")
    deny = sum(1 for _, d in records if d.decision == "DENY")
    human = sum(1 for _, d in records if d.decision == "HUMAN_APPROVAL_REQUIRED")
    
    security_events = sum(1 for e in events if e.event_type.startswith("SECURITY_") or "violation" in e.event_type.lower())
    
    # Normally latencies would be queried from DB, returning 0 if none
    return {
        "organization_id": user.organization_id,
        "total_requests": total_decisions,
        "decisions": {
            "ALLOW": allow,
            "DENY": deny,
            "HUMAN_APPROVAL_REQUIRED": human
        },
        "security_events_count": security_events,
        "error_count": 0, # Mapped via central logging system in real world
    }
