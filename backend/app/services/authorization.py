from datetime import UTC, datetime

from app.domain.models import CheckStatus, ComponentResult, Evidence, TransactionRequest


class AuthorizationService:
    def evaluate(self, request: TransactionRequest, now: datetime | None = None) -> ComponentResult:
        now = now or datetime.now(UTC)
        auth = request.authorization
        codes: list[str] = []
        evidence: list[Evidence] = []

        if auth.organization_id != request.organization_id:
            codes.append("AUTH_TENANT_MISMATCH")
        if auth.user_id != request.user.id:
            codes.append("AUTH_USER_MISMATCH")
        if auth.agent_id != request.agent.id:
            codes.append("AUTH_AGENT_MISMATCH")
        if auth.status != "ACTIVE":
            codes.append("AUTH_INACTIVE")
        if not (auth.valid_from <= now <= auth.valid_until):
            codes.append("AUTH_EXPIRED_OR_NOT_YET_VALID")
        if request.amount.currency != auth.currency:
            codes.append("AUTH_CURRENCY_MISMATCH")
        if request.amount.amount > auth.max_transaction_amount:
            codes.append("AUTH_AMOUNT_EXCEEDS_LIMIT")
        if auth.allowed_actions and request.action not in auth.allowed_actions:
            codes.append("AUTH_ACTION_NOT_ALLOWED")
        if auth.allowed_merchants and request.merchant_name.lower() not in {
            merchant.lower() for merchant in auth.allowed_merchants
        }:
            codes.append("AUTH_MERCHANT_NOT_ALLOWED")
        if auth.allowed_categories and request.merchant_category.lower() not in {
            category.lower() for category in auth.allowed_categories
        }:
            codes.append("AUTH_CATEGORY_NOT_ALLOWED")
        if auth.allowed_countries and request.merchant_country.upper() not in {
            country.upper() for country in auth.allowed_countries
        }:
            codes.append("AUTH_COUNTRY_NOT_ALLOWED")

        if auth.require_human_above_amount and request.amount.amount > auth.require_human_above_amount:
            evidence.append(
                Evidence(
                    evidence_type="authorization",
                    source_id=auth.id,
                    source_text="Authorization requires human approval above configured amount.",
                    metadata={"threshold": auth.require_human_above_amount},
                )
            )
            return ComponentResult(
                status=CheckStatus.ambiguous,
                reason_codes=["AUTH_HUMAN_APPROVAL_THRESHOLD"],
                summary="Authorization is valid but exceeds the human approval threshold.",
                evidence=evidence,
            )

        if codes:
            return ComponentResult(
                status=CheckStatus.fail,
                reason_codes=codes,
                summary="Deterministic authorization constraints failed.",
                evidence=evidence,
            )

        return ComponentResult(
            status=CheckStatus.pass_,
            reason_codes=["AUTHORIZATION_VALID"],
            summary="Authorization is active, tenant-bound, unexpired, and transaction constraints fit.",
            evidence=[
                Evidence(
                    evidence_type="authorization",
                    source_id=auth.id,
                    source_text="Authorization constraints matched amount, currency, action, merchant, category, and geography.",
                )
            ],
        )

