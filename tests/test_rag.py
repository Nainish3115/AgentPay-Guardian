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
    assert result.metadata["version"] == "4.2"
