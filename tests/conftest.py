import pytest
from app.services.rate_limiter import evaluate_rate_limiter

@pytest.fixture(autouse=True)
def reset_rate_limiter():
    evaluate_rate_limiter._store.clear()
    yield
    evaluate_rate_limiter._store.clear()
