from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Decision(StrEnum):
    allow = "ALLOW"
    deny = "DENY"
    human_approval_required = "HUMAN_APPROVAL_REQUIRED"


class CheckStatus(StrEnum):
    pass_ = "PASS"
    fail = "FAIL"
    ambiguous = "AMBIGUOUS"


class RiskLevel(StrEnum):
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"
    critical = "CRITICAL"


class SourceTrustLevel(StrEnum):
    trusted = "TRUSTED"
    constrained = "CONSTRAINED"
    untrusted = "UNTRUSTED"


class Money(BaseModel):
    amount: float = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class Actor(BaseModel):
    id: str
    organization_id: str
    name: str


class Agent(Actor):
    agent_type: str
    trust_level: SourceTrustLevel = SourceTrustLevel.constrained


class User(Actor):
    email: str
    role: str


class Authorization(BaseModel):
    id: str
    organization_id: str
    user_id: str
    agent_id: str
    status: str = "ACTIVE"
    max_transaction_amount: float = Field(ge=0)
    daily_limit: float | None = Field(default=None, ge=0)
    monthly_limit: float | None = Field(default=None, ge=0)
    currency: str = "INR"
    valid_from: datetime
    valid_until: datetime
    allowed_categories: list[str] = Field(default_factory=list)
    allowed_merchants: list[str] = Field(default_factory=list)
    allowed_countries: list[str] = Field(default_factory=list)
    allowed_actions: list[str] = Field(default_factory=lambda: ["purchase"])
    require_human_above_amount: float | None = Field(default=None, ge=0)


class Intent(BaseModel):
    purpose: str
    object: str | None = None
    maximum_amount: float | None = Field(default=None, ge=0)
    currency: str | None = None
    allowed_categories: list[str] = Field(default_factory=list)
    allowed_merchants: list[str] = Field(default_factory=list)
    allowed_countries: list[str] = Field(default_factory=list)
    required_attributes: list[str] = Field(default_factory=list)
    forbidden_attributes: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None
    original_text: str
    confidence: float = Field(default=0.8, ge=0, le=1)


class TransactionItem(BaseModel):
    name: str
    description: str = ""
    quantity: int = Field(default=1, ge=1)
    unit_price: float = Field(ge=0)
    category: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExternalContext(BaseModel):
    source_type: str
    trust_level: SourceTrustLevel
    content: str
    url: str | None = None


class TransactionRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    organization_id: str
    user: User
    agent: Agent
    authorization: Authorization
    merchant_name: str
    merchant_category: str
    merchant_country: str
    merchant_risk_level: RiskLevel = RiskLevel.low
    action: str = "purchase"
    amount: Money
    idempotency_key: str
    external_reference: str | None = None
    original_user_intent: str
    agent_plan: str
    items: list[TransactionItem]
    contexts: list[ExternalContext] = Field(default_factory=list)
    transaction_history: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Evidence(BaseModel):
    evidence_type: str
    source_id: str
    source_text: str
    relevance_score: float = Field(default=1, ge=0, le=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ComponentResult(BaseModel):
    status: CheckStatus
    reason_codes: list[str] = Field(default_factory=list)
    summary: str
    evidence: list[Evidence] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RiskSignal(BaseModel):
    signal_type: str
    value: str
    severity: RiskLevel
    source: str


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    request_id: str
    decision: Decision
    reason_codes: list[str]
    summary: str
    confidence: float = Field(ge=0, le=1)
    authorization: ComponentResult
    policy: ComponentResult
    intent: ComponentResult
    security: ComponentResult
    risk_level: RiskLevel
    risk_score: float = Field(ge=0, le=1)
    risk_signals: list[RiskSignal]
    evidence: list[Evidence]
    audit_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

