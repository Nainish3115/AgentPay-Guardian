import jwt
import pytest
from datetime import UTC, datetime, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.config import get_settings
from app.demo import base_request

client = TestClient(app)
settings = get_settings()


def test_missing_authorization_header():
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"))
    assert res.status_code == 401


def test_malformed_bearer_token():
    req = base_request()
    headers = {"Authorization": "Bearer not-a-valid-jwt-token"}
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_expired_jwt_token():
    past_exp = datetime.now(UTC) - timedelta(hours=2)
    token = jwt.encode(
        {"sub": "user-1", "org": "org-demo", "role": "ADMIN", "exp": past_exp},
        settings.jwt_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_tampered_signature():
    token = jwt.encode(
        {"sub": "user-1", "org": "org-demo", "role": "ADMIN"},
        "wrong-secret-key",
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_missing_sub_claim():
    token = jwt.encode(
        {"org": "org-demo", "role": "ADMIN"},
        settings.jwt_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_missing_org_claim():
    token = jwt.encode(
        {"sub": "user-1", "role": "ADMIN"},
        settings.jwt_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_missing_role_claim():
    token = jwt.encode(
        {"sub": "user-1", "org": "org-demo"},
        settings.jwt_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401


def test_invalid_role_claim():
    token = jwt.encode(
        {"sub": "user-1", "org": "org-demo", "role": "SUPERADMIN_ROOT"},
        settings.jwt_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    req = base_request()
    res = client.post("/api/v1/evaluate", json=req.model_dump(mode="json"), headers=headers)
    assert res.status_code == 401
