from fastapi.testclient import TestClient

from app.demo import base_request
from app.main import app


client = TestClient(app)


def test_api_evaluate_returns_explainable_decision() -> None:
    request = base_request()
    request.request_id = "api-evaluate"
    request.idempotency_key = "api-evaluate"
    response = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "ALLOW"
    assert payload["checks"]["authorization"] == "PASS"
    assert payload["human_summary"]
    assert payload["decision_version"] == "decision-engine-v0.2"


def test_api_transaction_access_is_tenant_filtered() -> None:
    request = base_request()
    request.request_id = "api-tenant-filter"
    request.idempotency_key = "api-tenant-filter"
    created = client.post("/api/v1/evaluate", json=request.model_dump(mode="json"))
    assert created.status_code == 200

    allowed = client.get(
        f"/api/v1/transactions/{request.request_id}",
        params={"organization_id": request.organization_id},
    )
    denied = client.get(
        f"/api/v1/transactions/{request.request_id}",
        params={"organization_id": "other-org"},
    )

    assert allowed.status_code == 200
    assert denied.status_code == 404


def test_api_policy_ingest_and_retrieve_returns_grounded_chunk() -> None:
    ingest = client.post(
        "/api/v1/policies/ingest",
        json={
            "organization_id": "api-org",
            "policy_id": "api-policy",
            "policy_name": "API Policy",
            "policy_version": "1",
            "document_id": "api-doc",
            "content": "# Section 1\nAgents may buy work laptops under INR 80000.",
        },
    )
    assert ingest.status_code == 200

    retrieved = client.post(
        "/api/v1/policies/retrieve",
        json={"organization_id": "api-org", "query": "work laptop", "top_k": 1},
    )

    assert retrieved.status_code == 200
    evidence = retrieved.json()[0]
    assert evidence["metadata"]["policy_id"] == "api-policy"
    assert "work laptops" in evidence["source_text"]


def test_api_intent_extract_returns_hash() -> None:
    response = client.post("/api/v1/intents/extract", json={"text": "Buy office equipment under INR 50000."})

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent_hash"]
    assert payload["max_amount"] == 50000
