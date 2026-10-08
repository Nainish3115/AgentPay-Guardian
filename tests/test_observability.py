import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth import create_access_token
from app.services.rate_limiter import evaluate_rate_limiter

client = TestClient(app)

def test_health_and_ready() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "agentpay-guardian"}
    
    res = client.get("/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready"}

def test_request_id_in_response() -> None:
    res = client.get("/health", headers={"X-Request-ID": "test-12345"})
    assert res.status_code == 200
    assert res.headers["x-request-id"] == "test-12345"
    
    res2 = client.get("/health")
    assert res2.status_code == 200
    assert "x-request-id" in res2.headers
    assert res2.headers["x-request-id"] != "test-12345"

def test_error_handling_format() -> None:
    token = create_access_token({"sub": "admin", "org": "org-error", "role": "ADMIN"})
    # Trigger 422 Unprocessable Entity
    res = client.post("/api/v1/evaluate", headers={"Authorization": f"Bearer {token}"}, json={"bad": "payload"})
    assert res.status_code == 422
    # Trigger 404 Not Found at a non-existent path
    res_404 = client.get("/api/v1/does_not_exist_at_all", headers={"Authorization": f"Bearer {token}"})
    assert res_404.status_code == 404
    body = res_404.json()
    assert "error" in body
    assert body["error"]["code"] == "HTTP_ERROR"
    assert "request_id" in body["error"]
    
def test_rate_limiter() -> None:
    from app.demo import base_request
    org_id = "org-rate-limit"
    orig_requests = evaluate_rate_limiter.requests
    orig_window = evaluate_rate_limiter.window
    evaluate_rate_limiter.requests = 2
    evaluate_rate_limiter.window = 10
    try:
        token = create_access_token({"sub": "admin", "org": org_id, "role": "ADMIN"})
        headers = {"Authorization": f"Bearer {token}"}
        
        req_obj = base_request()
        payload = req_obj.model_dump(mode="json")
        
        # Reset store
        evaluate_rate_limiter._store[org_id] = []
        
        res1 = client.post("/api/v1/evaluate", headers=headers, json=payload)
        assert res1.status_code == 200
        
        payload["request_id"] = "r2"
        res2 = client.post("/api/v1/evaluate", headers=headers, json=payload)
        assert res2.status_code == 200
        
        payload["request_id"] = "r3"
        res3 = client.post("/api/v1/evaluate", headers=headers, json=payload)
        assert res3.status_code == 429
        assert res3.json()["error"]["message"] == "Too Many Requests"
    finally:
        evaluate_rate_limiter.requests = orig_requests
        evaluate_rate_limiter.window = orig_window