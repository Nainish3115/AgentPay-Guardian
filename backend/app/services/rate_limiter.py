import time
from fastapi import HTTPException

# DEVELOPMENT ONLY
# In production, use a shared Redis store to enforce limits across all API instances.
class InMemoryRateLimiter:
    def __init__(self, requests: int, window: int):
        self.requests = requests
        self.window = window
        self._store: dict[str, list[float]] = {}

    def check(self, key: str) -> None:
        now = time.time()
        
        if key not in self._store:
            self._store[key] = []
            
        # Clear old tokens
        self._store[key] = [t for t in self._store[key] if now - t < self.window]
        
        if len(self._store[key]) >= self.requests:
            raise HTTPException(status_code=429, detail="Too Many Requests")
            
        self._store[key].append(now)

# 10 requests per 1 second window per organization
evaluate_rate_limiter = InMemoryRateLimiter(requests=10, window=1)

def rate_limit_evaluate(organization_id: str) -> None:
    evaluate_rate_limiter.check(organization_id)