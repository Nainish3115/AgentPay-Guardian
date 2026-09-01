from app.demo import base_request
from app.services.policy import PolicyDocument, PolicyRule, PolicyService


def test_policy_service_filters_by_organization() -> None:
    request = base_request()
    unrelated_policy = PolicyDocument(
        policy_id="other",
        name="Other Tenant Lockdown",
        version="1",
        organization_id="other-org",
        rules=[
            PolicyRule(
                rule_id="OTHER-1",
                description="Would deny everything if cross-tenant filtering failed.",
                condition={"agent_type": "employee-shopping-agent"},
                constraint={"max_transaction_amount": 1},
            )
        ],
    )

    response = PolicyService([unrelated_policy]).evaluate(request)
    assert response.status == "PASS"
    assert "POLICY_COMPLIANT" in response.reason_codes

