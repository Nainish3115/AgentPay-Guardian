from app.domain.models import CheckStatus, Decision, EvaluationResponse, RiskLevel, TransactionRequest
from app.services.audit import AuditLog, audit_log
from app.services.authorization import AuthorizationService
from app.services.intent import IntentService
from app.services.policy import PolicyService
from app.services.risk import RiskService
from app.services.security import SecurityService


class DecisionEngine:
    def __init__(
        self,
        authorization_service: AuthorizationService | None = None,
        policy_service: PolicyService | None = None,
        intent_service: IntentService | None = None,
        security_service: SecurityService | None = None,
        risk_service: RiskService | None = None,
        audit: AuditLog | None = None,
    ) -> None:
        self.authorization_service = authorization_service or AuthorizationService()
        self.policy_service = policy_service or PolicyService()
        self.intent_service = intent_service or IntentService()
        self.security_service = security_service or SecurityService()
        self.risk_service = risk_service or RiskService()
        self.audit = audit or audit_log

    def evaluate(self, request: TransactionRequest) -> EvaluationResponse:
        auth = self.authorization_service.evaluate(request)
        policy = self.policy_service.evaluate(request, as_of=request.created_at)
        intent = self.intent_service.verify(request)
        security = self.security_service.evaluate(request)

        hard_failure = (
            auth.status == CheckStatus.fail
            or policy.status == CheckStatus.fail
            or security.status == CheckStatus.fail
            or intent.status == CheckStatus.fail
        )
        ambiguity = auth.status == CheckStatus.ambiguous or intent.status == CheckStatus.ambiguous
        risk_score, risk_level, risk_signals = self.risk_service.score(
            request=request,
            intent_failed=intent.status != CheckStatus.pass_,
            policy_failed=policy.status != CheckStatus.pass_,
            security_failed=security.status != CheckStatus.pass_,
        )

        if hard_failure:
            decision = Decision.deny
            summary = "Guardian denied the transaction because deterministic controls failed."
        elif ambiguity or risk_level in {RiskLevel.medium, RiskLevel.high}:
            decision = Decision.human_approval_required
            summary = "Guardian requires human approval because intent or risk is not clearly acceptable."
        elif risk_level == RiskLevel.critical:
            decision = Decision.deny
            summary = "Guardian denied the transaction because risk is critical."
        else:
            decision = Decision.allow
            summary = "Guardian allowed the transaction after authorization, policy, intent, security, and risk checks passed."

        reason_codes = (
            auth.reason_codes
            + policy.reason_codes
            + intent.reason_codes
            + security.reason_codes
            + [signal.signal_type.upper() for signal in risk_signals]
        )
        evidence = auth.evidence + policy.evidence + intent.evidence + security.evidence

        provisional = {
            "request_id": request.request_id,
            "decision": decision.value,
            "reason_codes": reason_codes,
            "risk_score": risk_score,
            "risk_level": risk_level.value,
            "checks": {
                "authorization": auth.status.value,
                "policy": policy.status.value,
                "intent": intent.status.value,
                "security": security.status.value,
                "risk": risk_level.value,
            },
            "intent_hash": request.intent_hash or intent.metadata.get("extracted_intent", {}).get("intent_hash"),
            "authorization_id": request.authorization.id,
            "policy_versions": policy.metadata.get("applied_policy_versions", []),
            "evidence_ids": [item.source_id for item in evidence],
        }
        audit_event = self.audit.append(
            organization_id=request.organization_id,
            event_type="DECISION_CREATED",
            entity_type="transaction_request",
            entity_id=request.request_id,
            payload=provisional,
        )

        confidence = 0.94 if decision == Decision.allow else 0.82
        if ambiguity:
            confidence = 0.68

        return EvaluationResponse(
            request_id=request.request_id,
            decision=decision,
            reason_codes=reason_codes,
            summary=summary,
            confidence=confidence,
            authorization=auth,
            policy=policy,
            intent=intent,
            security=security,
            risk_level=risk_level,
            risk_score=risk_score,
            risk_signals=risk_signals,
            evidence=evidence,
            checks={
                "authorization": auth.status.value,
                "policy": policy.status.value,
                "intent": intent.status.value,
                "security": security.status.value,
                "risk": risk_level.value,
            },
            human_summary=self._human_summary(request, decision, auth, policy, intent, security, risk_level),
            audit_hash=audit_event.event_hash,
        )

    def _human_summary(
        self,
        request: TransactionRequest,
        decision: Decision,
        auth: object,
        policy: object,
        intent: object,
        security: object,
        risk_level: RiskLevel,
    ) -> str:
        return (
            f"User asked: {request.original_user_intent} "
            f"Agent attempted: {request.agent_plan} "
            f"Authorization {request.authorization.id}: {auth.summary} "
            f"Policy: {policy.summary} "
            f"Intent: {intent.summary} "
            f"Security: {security.summary} "
            f"Risk: {risk_level.value}. "
            f"Final decision: {decision.value}."
        )
