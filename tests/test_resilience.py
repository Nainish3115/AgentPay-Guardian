import pytest
from app.demo import base_request
from app.domain.models import Decision, EvaluationResponse
from app.services.payments import MockPaymentProvider

def test_payment_provider_resilience() -> None:
    request = base_request()
    provider = MockPaymentProvider()
    
    # Simulate a human approval required decision
    decision_human = EvaluationResponse.model_construct(decision=Decision.human_approval_required)
    result_human = provider.execute(request, decision_human)
    assert result_human.status == "NOT_EXECUTED"
    
    # Simulate a deny decision
    decision_deny = EvaluationResponse.model_construct(decision=Decision.deny)
    result_deny = provider.execute(request, decision_deny)
    assert result_deny.status == "NOT_EXECUTED"
    
    # Simulate an allow decision
    decision_allow = EvaluationResponse.model_construct(decision=Decision.allow)
    result_allow = provider.execute(request, decision_allow)
    assert result_allow.status == "SUCCESS"

def test_approval_mutation_resilience() -> None:
    from app.services.approvals import InMemoryApprovalStore, ApprovalService
    from app.services.transactions import InMemoryTransactionStore
    
    tx_store = InMemoryTransactionStore()
    app_store = InMemoryApprovalStore()
    service = ApprovalService(store=app_store)
    
    request = base_request()
    decision = EvaluationResponse.model_construct(decision=Decision.human_approval_required, reason_codes=["RISK"], evidence=[], checks={})
    
    approval = service.create(request, decision)
    
    # Mutate the transaction maliciously before approval
    request.amount.amount = 999999
    
    # In Phase 3, this was designed to return a cancelled approval rather than raise an exception
    # to preserve the cryptographic audit trail of the mutation attempt.
    result = service.approve(approval.id, "reviewer-123", request)
    assert result.status == "CANCELLED"
    assert result.reviewer_decision == "TRANSACTION_CHANGED"