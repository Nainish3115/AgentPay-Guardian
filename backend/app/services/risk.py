from datetime import timedelta

from app.domain.models import RiskLevel, RiskSignal, TransactionRequest


class RiskService:
    def score(self, request: TransactionRequest, intent_failed: bool, policy_failed: bool, security_failed: bool) -> tuple[float, RiskLevel, list[RiskSignal]]:
        signals: list[RiskSignal] = []
        score = 0.05

        if request.amount.amount > request.authorization.max_transaction_amount * 0.9:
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

        recent = [
            tx
            for tx in request.transaction_history
            if tx.get("agent_id") == request.agent.id
            and tx.get("created_at")
            and request.created_at - tx["created_at"] <= timedelta(minutes=3)
        ]
        if len(recent) >= 20:
            score += 0.35
            signals.append(RiskSignal(signal_type="velocity_anomaly", value=str(len(recent)), severity=RiskLevel.high, source="behavior_engine"))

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

