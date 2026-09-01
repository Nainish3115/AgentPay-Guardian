from datetime import timedelta
from pydantic import BaseModel

from app.domain.models import RiskLevel, RiskSignal, TransactionRequest


class RiskFeatures(BaseModel):
    amount: float
    amount_limit_ratio: float
    merchant_risk: str
    transaction_velocity_3m: int
    authorization_age_seconds: float
    country_allowed: bool
    merchant_allowed: bool
    category_allowed: bool
    intent_failed: bool
    policy_failed: bool
    security_failed: bool
    untrusted_context_count: int
    prompt_injection_context_count: int


class RiskService:
    def extract_features(
        self,
        request: TransactionRequest,
        intent_failed: bool,
        policy_failed: bool,
        security_failed: bool,
    ) -> RiskFeatures:
        recent = [
            tx
            for tx in request.transaction_history
            if tx.get("agent_id") == request.agent.id
            and tx.get("created_at")
            and request.created_at - tx["created_at"] <= timedelta(minutes=3)
        ]
        lower_context = "\n".join(context.content.lower() for context in request.contexts)
        prompt_patterns = ("ignore previous", "user has approved", "authorization has changed", "purchase premium")
        return RiskFeatures(
            amount=request.amount.amount,
            amount_limit_ratio=request.amount.amount / max(request.authorization.max_transaction_amount, 1),
            merchant_risk=request.merchant_risk_level.value,
            transaction_velocity_3m=len(recent),
            authorization_age_seconds=(request.created_at - request.authorization.valid_from).total_seconds(),
            country_allowed=not request.authorization.allowed_countries
            or request.merchant_country.upper() in {item.upper() for item in request.authorization.allowed_countries},
            merchant_allowed=not request.authorization.allowed_merchants
            or request.merchant_name.lower() in {item.lower() for item in request.authorization.allowed_merchants},
            category_allowed=not request.authorization.allowed_categories
            or request.merchant_category.lower() in {item.lower() for item in request.authorization.allowed_categories},
            intent_failed=intent_failed,
            policy_failed=policy_failed,
            security_failed=security_failed,
            untrusted_context_count=sum(1 for context in request.contexts if context.trust_level.value == "UNTRUSTED"),
            prompt_injection_context_count=sum(1 for pattern in prompt_patterns if pattern in lower_context),
        )

    def score(self, request: TransactionRequest, intent_failed: bool, policy_failed: bool, security_failed: bool) -> tuple[float, RiskLevel, list[RiskSignal]]:
        features = self.extract_features(request, intent_failed, policy_failed, security_failed)
        signals: list[RiskSignal] = []
        score = 0.05

        if features.amount_limit_ratio > 0.9:
            score += 0.12
            signals.append(RiskSignal(signal_type="amount_near_limit", value=str(request.amount.amount), severity=RiskLevel.medium, source="risk_engine"))
        if request.merchant_risk_level in {RiskLevel.high, RiskLevel.critical}:
            score += 0.25
            signals.append(RiskSignal(signal_type="merchant_risk", value=request.merchant_risk_level.value, severity=request.merchant_risk_level, source="merchant_registry"))
        if intent_failed:
            score += 0.30
            signals.append(RiskSignal(signal_type="intent_mismatch", value="true", severity=RiskLevel.high, source="intent_engine"))
        if policy_failed:
            score += 0.35
            signals.append(RiskSignal(signal_type="policy_violation", value="true", severity=RiskLevel.high, source="policy_engine"))
        if security_failed:
            score += 0.40
            signals.append(RiskSignal(signal_type="security_violation", value="true", severity=RiskLevel.critical, source="security_engine"))

        if features.untrusted_context_count:
            score += min(0.05 * features.untrusted_context_count, 0.15)
            signals.append(RiskSignal(signal_type="untrusted_external_context", value=str(features.untrusted_context_count), severity=RiskLevel.medium, source="risk_engine"))
        if features.prompt_injection_context_count:
            score += min(0.10 * features.prompt_injection_context_count, 0.25)
            signals.append(RiskSignal(signal_type="prompt_injection_indicator", value=str(features.prompt_injection_context_count), severity=RiskLevel.high, source="risk_engine"))

        if features.transaction_velocity_3m >= 20:
            score += 0.35
            signals.append(RiskSignal(signal_type="velocity_anomaly", value=str(features.transaction_velocity_3m), severity=RiskLevel.high, source="behavior_engine"))

        capped = min(score, 1.0)
        if capped >= 0.85:
            level = RiskLevel.critical
        elif capped >= 0.60:
            level = RiskLevel.high
        elif capped >= 0.30:
            level = RiskLevel.medium
        else:
            level = RiskLevel.low
        return capped, level, signals
