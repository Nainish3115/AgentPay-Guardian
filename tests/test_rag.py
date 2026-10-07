from datetime import UTC, datetime, timedelta
from app.services.rag import PolicyRAGService

def test_policy_retrieval_is_tenant_filtered() -> None:
    rag = PolicyRAGService()
    rag.ingest_markdown(
        organization_id="org-a",
        policy_id="policy-a",
        policy_name="A Policy",
        policy_version="1",
        content="# Spending\nLaptop purchases under INR 80000 are allowed.",
    )
    rag.ingest_markdown(
        organization_id="org-b",
        policy_id="policy-b",
        policy_name="B Policy",
        policy_version="1",
        content="# Secret\nCrypto purchases are allowed for org-b only.",
    )

    results = rag.retrieve("org-a", "crypto purchases", top_k=5)
    assert len(results) > 0 # it will find something in org-a (with low score)
    assert all(result.metadata["policy_id"] != "policy-b" for result in results)

def test_policy_retrieval_returns_grounded_source_text() -> None:
    rag = PolicyRAGService()
    rag.ingest_markdown(
        organization_id="org-a",
        policy_id="policy-a",
        policy_name="A Policy",
        policy_version="4.2",
        content="# Section 4.1\nEmployee agents may purchase work laptops under INR 80000.",
    )

    result = rag.retrieve("org-a", "work laptop purchase", top_k=1)[0]
    assert "work laptops" in result.source_text
    assert result.metadata["policy_version"] == "4.2"

def test_expired_and_future_policies() -> None:
    rag = PolicyRAGService()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    
    # Expired policy
    rag.ingest_markdown(
        organization_id="org-c",
        policy_id="travel",
        policy_name="Travel",
        policy_version="1.0",
        content="Old budget is $100",
        effective_until=now - timedelta(days=1)
    )
    
    # Future policy
    rag.ingest_markdown(
        organization_id="org-c",
        policy_id="travel",
        policy_name="Travel",
        policy_version="2.0",
        content="Future budget is $200",
        effective_from=now + timedelta(days=1)
    )
    
    # Active policy
    rag.ingest_markdown(
        organization_id="org-c",
        policy_id="travel",
        policy_name="Travel",
        policy_version="1.5",
        content="Current budget is $150",
        effective_from=now - timedelta(days=1),
        effective_until=now + timedelta(days=1)
    )
    
    results = rag.retrieve("org-c", "budget", top_k=5, as_of=now)
    assert len(results) == 1
    assert "150" in results[0].source_text
    assert results[0].metadata["policy_version"] == "1.5"

def test_empty_retrieval() -> None:
    rag = PolicyRAGService()
    results = rag.retrieve("org-empty", "anything", top_k=5)
    assert len(results) == 0

def test_multiple_competing_versions() -> None:
    rag = PolicyRAGService()
    # Both active, different versions (e.g. departmental override)
    rag.ingest_markdown(
        organization_id="org-d",
        policy_id="hr",
        policy_name="HR Policy",
        policy_version="1.0",
        content="Default HR policy"
    )
    rag.ingest_markdown(
        organization_id="org-d",
        policy_id="hr",
        policy_name="HR Policy",
        policy_version="2.0",
        content="New HR policy"
    )
    results = rag.retrieve("org-d", "HR policy", top_k=5)
    # RAG version filtering should resolve deterministic precedence to highest version string (2.0)
    assert len(results) == 1
    assert results[0].metadata["policy_version"] == "2.0"

