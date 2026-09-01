from dataclasses import dataclass
from typing import Any

from app.domain.models import CheckStatus, ComponentResult, Evidence, TransactionRequest


@dataclass(frozen=True)
class PolicyRule:
    rule_id: str
    description: str
    condition: dict[str, Any]
    constraint: dict[str, Any]
    effect: str = "DENY"
    evidence_text: str = ""


@dataclass(frozen=True)
class PolicyDocument:
    policy_id: str
    name: str
    version: str
    organization_id: str
    rules: list[PolicyRule]


class PolicyService:
    def __init__(self, policies: list[PolicyDocument] | None = None) -> None:
        self._policies = policies or [default_corporate_policy()]

    def evaluate(self, request: TransactionRequest) -> ComponentResult:
        policies = [p for p in self._policies if p.organization_id == request.organization_id]
        violations: list[str] = []
        evidence: list[Evidence] = []

        for policy in policies:
            for rule in policy.rules:
                if not self._condition_matches(rule.condition, request):
                    continue
                failed = self._failed_constraints(rule.constraint, request)
                if failed:
                    violations.extend(f"{rule.rule_id}:{code}" for code in failed)
                    evidence.append(
                        Evidence(
                            evidence_type="policy",
                            source_id=f"{policy.policy_id}@{policy.version}:{rule.rule_id}",
                            source_text=rule.evidence_text or rule.description,
                            metadata={
                                "policy": policy.name,
                                "version": policy.version,
                                "failed_constraints": failed,
                            },
                        )
                    )

        if violations:
            return ComponentResult(
                status=CheckStatus.fail,
                reason_codes=violations,
                summary="One or more deterministic policy constraints failed.",
                evidence=evidence,
            )

        return ComponentResult(
            status=CheckStatus.pass_,
            reason_codes=["POLICY_COMPLIANT"],
            summary="Structured policy rules applicable to this transaction passed.",
            evidence=[
                Evidence(
                    evidence_type="policy",
                    source_id="corp-purchasing@4.2:baseline",
                    source_text="Corporate Purchasing Policy v4.2 permits approved work equipment purchases within delegated limits.",
                    metadata={"policy": "Corporate Purchasing Policy", "version": "4.2"},
                )
            ],
        )

    def _condition_matches(self, condition: dict[str, Any], request: TransactionRequest) -> bool:
        for key, expected in condition.items():
            actual = self._read_field(key, request)
            if isinstance(expected, list):
                if actual not in expected:
                    return False
            elif actual != expected:
                return False
        return True

    def _failed_constraints(self, constraint: dict[str, Any], request: TransactionRequest) -> list[str]:
        failed: list[str] = []
        for key, expected in constraint.items():
            actual = self._read_field(key, request)
            if key == "max_transaction_amount" and request.amount.amount > float(expected):
                failed.append("POLICY_AMOUNT_EXCEEDED")
            elif key == "allowed_categories" and actual.lower() not in {
                item.lower() for item in expected
            }:
                failed.append("POLICY_CATEGORY_NOT_ALLOWED")
            elif key == "allowed_countries" and actual.upper() not in {item.upper() for item in expected}:
                failed.append("POLICY_COUNTRY_NOT_ALLOWED")
            elif key == "allowed_merchants" and expected and actual.lower() not in {
                item.lower() for item in expected
            }:
                failed.append("POLICY_MERCHANT_NOT_ALLOWED")
        return failed

    def _read_field(self, key: str, request: TransactionRequest) -> Any:
        field_map = {
            "agent_type": request.agent.agent_type,
            "max_transaction_amount": request.amount.amount,
            "allowed_categories": request.merchant_category,
            "allowed_countries": request.merchant_country,
            "allowed_merchants": request.merchant_name,
        }
        return field_map[key]


def default_corporate_policy() -> PolicyDocument:
    return PolicyDocument(
        policy_id="corp-purchasing",
        name="Corporate Purchasing Policy",
        version="4.2",
        organization_id="org-demo",
        rules=[
            PolicyRule(
                rule_id="CP-4.1",
                description="Employee shopping agents may buy approved work equipment in India up to INR 80,000.",
                condition={"agent_type": "employee-shopping-agent"},
                constraint={
                    "max_transaction_amount": 80000,
                    "allowed_categories": ["laptop", "computer", "office_equipment"],
                    "allowed_countries": ["IN"],
                    "allowed_merchants": ["Amazon", "Dell", "Lenovo", "Example Electronics"],
                },
                evidence_text="Section 4.1: Employee shopping agents may purchase approved work equipment from approved merchants in India up to INR 80,000.",
            ),
            PolicyRule(
                rule_id="CP-6.2",
                description="Cryptocurrency purchases are outside procurement scope.",
                condition={"agent_type": "employee-shopping-agent"},
                constraint={"allowed_categories": ["laptop", "computer", "office_equipment"]},
                evidence_text="Section 6.2: Corporate procurement agents must not purchase cryptocurrency or speculative assets.",
            ),
        ],
    )

