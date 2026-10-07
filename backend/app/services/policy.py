from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol
import json

from sqlalchemy import select
from app.database.session import build_session_factory
from app.database.models import Policy as DBPolicy, PolicyVersion as DBPolicyVersion
from app.domain.models import CheckStatus, ComponentResult, Evidence, TransactionRequest
from app.services.rag import PolicyRAGService


@dataclass(frozen=True)
class MachinePolicyConstraint:
    constraint_type: str
    parameters: dict[str, Any]
    reason_code: str
    description: str


@dataclass(frozen=True)
class PolicyRule:
    rule_id: str
    description: str
    condition: dict[str, Any]
    constraints: list[MachinePolicyConstraint]
    effect: str = "DENY"
    evidence_text: str = ""


@dataclass(frozen=True)
class PolicyDocument:
    policy_id: str
    name: str
    version: str
    organization_id: str
    rules: list[PolicyRule]
    effective_from: datetime
    effective_until: datetime | None = None
    status: str = "ACTIVE"
    content_hash: str | None = None


class PolicyStore(Protocol):
    def get_active_policies(self, organization_id: str, as_of: datetime) -> list[PolicyDocument]: ...


class InMemoryPolicyStore:
    def __init__(self, policies: list[PolicyDocument] | None = None) -> None:
        self._policies = policies or [default_corporate_policy()]

    def get_active_policies(self, organization_id: str, as_of: datetime) -> list[PolicyDocument]:
        return [
            policy
            for policy in self._policies
            if policy.organization_id == organization_id
            and policy.status == "ACTIVE"
            and policy.effective_from <= as_of
            and (policy.effective_until is None or policy.effective_until > as_of)
        ]


class PostgresPolicyStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)

    def get_active_policies(self, organization_id: str, as_of: datetime) -> list[PolicyDocument]:
        with self.session_factory() as session:
            results = session.execute(
                select(DBPolicy, DBPolicyVersion)
                .join(DBPolicyVersion, DBPolicy.id == DBPolicyVersion.policy_id)
                .where(
                    DBPolicy.organization_id == organization_id,
                    DBPolicy.status == "ACTIVE",
                    DBPolicy.effective_from <= as_of,
                )
            ).all()

            policies = []
            for db_pol, db_ver in results:
                if db_pol.effective_until and db_pol.effective_until <= as_of:
                    continue
                rules = []
                for rule_data in db_ver.structured_rules:
                    constraints = [
                        MachinePolicyConstraint(
                            constraint_type=c["constraint_type"],
                            parameters=c["parameters"],
                            reason_code=c["reason_code"],
                            description=c["description"],
                        )
                        for c in rule_data.get("constraints", [])
                    ]
                    rules.append(
                        PolicyRule(
                            rule_id=rule_data["rule_id"],
                            description=rule_data["description"],
                            condition=rule_data["condition"],
                            constraints=constraints,
                            effect=rule_data.get("effect", "DENY"),
                            evidence_text=rule_data.get("evidence_text", ""),
                        )
                    )
                policies.append(
                    PolicyDocument(
                        policy_id=db_pol.id,
                        name=db_pol.name,
                        version=db_ver.version,
                        organization_id=db_pol.organization_id,
                        rules=rules,
                        effective_from=db_pol.effective_from.replace(tzinfo=UTC) if db_pol.effective_from.tzinfo is None else db_pol.effective_from,
                        effective_until=db_pol.effective_until.replace(tzinfo=UTC) if db_pol.effective_until and db_pol.effective_until.tzinfo is None else db_pol.effective_until,
                        status=db_pol.status,
                        content_hash=db_ver.content_hash,
                    )
                )
            # fallback to in-memory defaults if empty so demo works seamlessly
            if not policies and organization_id == "org-demo":
                return [default_corporate_policy()]
            return policies


class PolicyService:
    def __init__(
        self,
        store: PolicyStore,
        retriever: PolicyRAGService | None = None,
    ) -> None:
        self.store = store
        self.retriever = retriever

    def evaluate(self, request: TransactionRequest, as_of: datetime | None = None) -> ComponentResult:
        as_of = as_of or request.created_at or datetime.now(UTC)
        policies = self.store.get_active_policies(request.organization_id, as_of)
        violations: list[str] = []
        evidence: list[Evidence] = []
        applied_policy_versions: list[str] = []

        for policy in policies:
            applied_policy_versions.append(f"{policy.policy_id}@{policy.version}")
            for rule in policy.rules:
                if not self._condition_matches(rule.condition, request):
                    continue
                failed = self._failed_constraints(rule.constraints, request)
                if failed:
                    violations.extend(f"{rule.rule_id}:{constraint.reason_code}" for constraint in failed)
                    evidence.append(
                        Evidence(
                            evidence_type="policy",
                            source_id=f"{policy.policy_id}@{policy.version}:{rule.rule_id}",
                            source_text=rule.evidence_text or rule.description,
                            metadata={
                                "policy_id": policy.policy_id,
                                "policy": policy.name,
                                "version": policy.version,
                                "failed_constraints": [constraint.reason_code for constraint in failed],
                            },
                        )
                    )

        retrieved_evidence = self._retrieve_grounding(request, as_of)
        evidence.extend(retrieved_evidence)

        if violations:
            return ComponentResult(
                status=CheckStatus.fail,
                reason_codes=violations,
                summary="One or more deterministic policy constraints failed.",
                evidence=evidence,
                metadata={"applied_policy_versions": applied_policy_versions},
            )

        return ComponentResult(
            status=CheckStatus.pass_,
            reason_codes=["POLICY_COMPLIANT"],
            summary="Structured policy rules applicable to this transaction passed.",
            evidence=evidence
            or [
                Evidence(
                    evidence_type="policy",
                    source_id="corp-purchasing@4.2:baseline",
                    source_text="Corporate Purchasing Policy v4.2 permits approved work equipment purchases within delegated limits.",
                    metadata={"policy_id": "corp-purchasing", "policy": "Corporate Purchasing Policy", "version": "4.2"},
                )
            ],
            metadata={"applied_policy_versions": applied_policy_versions},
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

    def _failed_constraints(
        self, constraints: list[MachinePolicyConstraint], request: TransactionRequest
    ) -> list[MachinePolicyConstraint]:
        failed: list[MachinePolicyConstraint] = []
        for constraint in constraints:
            params = constraint.parameters
            if (
                constraint.constraint_type == "MAX_AMOUNT"
                and request.amount.amount > float(params["amount"])
            ):
                failed.append(constraint)
            elif constraint.constraint_type == "ALLOWED_CATEGORIES" and request.merchant_category.lower() not in {
                item.lower() for item in params["categories"]
            }:
                failed.append(constraint)
            elif constraint.constraint_type == "ALLOWED_COUNTRIES" and request.merchant_country.upper() not in {
                item.upper() for item in params["countries"]
            }:
                failed.append(constraint)
            elif constraint.constraint_type == "ALLOWED_MERCHANTS" and params.get("merchants") and request.merchant_name.lower() not in {
                item.lower() for item in params["merchants"]
            }:
                failed.append(constraint)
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

    def _retrieve_grounding(self, request: TransactionRequest, as_of: datetime) -> list[Evidence]:
        if not self.retriever:
            return []
        query = " ".join(
            [
                request.original_user_intent,
                request.agent_plan,
                request.merchant_name,
                request.merchant_category,
                request.merchant_country,
                str(request.amount.amount),
                request.amount.currency,
            ]
        )
        return self.retriever.retrieve(request.organization_id, query, top_k=3, as_of=as_of)


def default_corporate_policy() -> PolicyDocument:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return PolicyDocument(
        policy_id="corp-purchasing",
        name="Corporate Purchasing Policy",
        version="4.2",
        organization_id="org-demo",
        effective_from=now,
        rules=[
            PolicyRule(
                rule_id="CP-4.1",
                description="Employee shopping agents may buy approved work equipment in India up to INR 80,000.",
                condition={"agent_type": "employee-shopping-agent"},
                constraints=[
                    MachinePolicyConstraint(
                        constraint_type="MAX_AMOUNT",
                        parameters={"amount": 80000, "currency": "INR"},
                        reason_code="POLICY_AMOUNT_EXCEEDED",
                        description="Maximum transaction amount is INR 80,000.",
                    ),
                    MachinePolicyConstraint(
                        constraint_type="ALLOWED_CATEGORIES",
                        parameters={"categories": ["laptop", "computer", "office_equipment"]},
                        reason_code="POLICY_CATEGORY_NOT_ALLOWED",
                        description="Only work equipment categories are allowed.",
                    ),
                    MachinePolicyConstraint(
                        constraint_type="ALLOWED_COUNTRIES",
                        parameters={"countries": ["IN"]},
                        reason_code="POLICY_COUNTRY_NOT_ALLOWED",
                        description="Purchases must be in India.",
                    ),
                    MachinePolicyConstraint(
                        constraint_type="ALLOWED_MERCHANTS",
                        parameters={"merchants": ["Amazon", "Dell", "Lenovo", "Example Electronics"]},
                        reason_code="POLICY_MERCHANT_NOT_ALLOWED",
                        description="Merchant must be approved.",
                    ),
                ],
                evidence_text="Section 4.1: Employee shopping agents may purchase approved work equipment from approved merchants in India up to INR 80,000.",
            ),
            PolicyRule(
                rule_id="CP-6.2",
                description="Cryptocurrency purchases are outside procurement scope.",
                condition={"agent_type": "employee-shopping-agent"},
                constraints=[
                    MachinePolicyConstraint(
                        constraint_type="ALLOWED_CATEGORIES",
                        parameters={"categories": ["laptop", "computer", "office_equipment"]},
                        reason_code="POLICY_CATEGORY_NOT_ALLOWED",
                        description="Cryptocurrency and speculative assets are not procurement categories.",
                    )
                ],
                evidence_text="Section 6.2: Corporate procurement agents must not purchase cryptocurrency or speculative assets.",
            ),
        ],
    )


def get_policy_service(database_url: str | None = None, retriever: PolicyRAGService | None = None) -> PolicyService:
    from app.config import get_settings
    db_url = database_url or get_settings().database_url
    if db_url.startswith("postgres"):
        store = PostgresPolicyStore(db_url)
    else:
        store = InMemoryPolicyStore()
    return PolicyService(store=store, retriever=retriever)
