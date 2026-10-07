from app.demo import base_request
from datetime import UTC, datetime

from app.services.policy import InMemoryPolicyStore, MachinePolicyConstraint, PolicyDocument, PolicyRule, PolicyService


def test_policy_service_filters_by_organization() -> None:
    request = base_request()
    unrelated_policy = PolicyDocument(
        policy_id="other",
        name="Other Tenant Lockdown",
        version="1",
        organization_id="other-org",
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        rules=[
            PolicyRule(
                rule_id="OTHER-1",
                description="Would deny everything if cross-tenant filtering failed.",
                condition={"agent_type": "employee-shopping-agent"},
                constraints=[
                    MachinePolicyConstraint(
                        constraint_type="MAX_AMOUNT",
                        parameters={"amount": 1, "currency": "INR"},
                        reason_code="POLICY_AMOUNT_EXCEEDED",
                        description="Tiny limit for another tenant.",
                    )
                ],
            )
        ],
    )

    response = PolicyService(store=InMemoryPolicyStore([unrelated_policy])).evaluate(request)
    assert response.status == "PASS"
    assert "POLICY_COMPLIANT" in response.reason_codes
