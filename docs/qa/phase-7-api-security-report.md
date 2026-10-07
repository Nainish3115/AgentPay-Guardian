# Phase 7 — API Completion & Security Report

## Executive Summary
Phase 7 audited and hardened the complete external API attack surface of AgentPay Guardian. Every exposed endpoint was verified against multi-tenant isolation (IDOR resistance), parameter tampering, strict Pydantic input schemas, RBAC constraints, SSRF protections, deterministic decision pipeline integrity, and safe error propagation.

All routes now consistently derive tenant identity from authenticated JWT claims, preventing client spoofing. Unsafe internal URLs (such as AWS metadata or loopback addresses) in external context payloads are actively detected and rejected with `SECURITY_SSRF_RISK_DETECTED`. Client attempts to inject decisions or risk scores are discarded in favor of deterministic engine evaluation, and object ID lookups strictly reject cross-tenant access with HTTP 404.

---

## API Inventory

| Method | Path | Auth? | Role Required | Tenant Scope | Input Model | Output Model | Status Codes | Sensitive? | Idempotency | Audit Event? |
|---|---|---|---|---|---|---|---|---|---|---|
| `GET` | `/health` | No | None | Global | None | `dict` | 200 | No | N/A | No |
| `GET` | `/ready` | No | None | Global | None | `dict` | 200, 503 | No | N/A | No |
| `POST` | `/api/v1/auth/token` | No | None | Global | OAuth2 Form | `Token` | 200, 401 | Yes | N/A | No |
| `POST` | `/v1/evaluate` & `/api/v1/evaluate` | Yes | Any | Token Org | `TransactionRequest` | `EvaluationResponse` | 200, 401, 422, 429 | Yes | Per (org, auth, key) | `DECISION_CREATED` |
| `POST` | `/api/v1/intents/extract` | Yes | Any | Token Org | `IntentExtractRequest` | `Intent` | 200, 401, 422 | No | N/A | No |
| `POST` | `/v1/payments/mock` & `/api/v1/payments/mock` | Yes | Any | Token Org | `TransactionRequest` | `dict` | 200, 401, 422 | Yes | Fingerprint Deduplication | Yes (via evaluate) |
| `POST` | `/v1/policies/ingest` & `/api/v1/policies/ingest` | Yes | ADMIN, SECURITY_ANALYST | Token Org | `PolicyIngestRequest` | `dict` | 200, 401, 403, 422 | Yes | Chunk Hash ID | No |
| `POST` | `/v1/policies/retrieve` & `/api/v1/policies/retrieve` | Yes | Any | Token Org | `PolicyRetrieveRequest` | `list[Evidence]` | 200, 401, 422 | Yes | N/A | No |
| `POST` | `/api/v1/approvals` | Yes | Any | Token Org | `TransactionRequest` | `ApprovalRequest` | 200, 401, 422 | Yes | Hash Freeze | Yes (via evaluate) |
| `POST` | `/api/v1/approvals/{id}/approve` | Yes | ADMIN, APPROVER | Token Org | `ApprovalActionRequest` | `ApprovalRequest` | 200, 400, 401, 403, 404, 409 | Yes | Freeze Hash Compare | No |
| `POST` | `/api/v1/approvals/{id}/deny` | Yes | ADMIN, APPROVER | Token Org | `ApprovalActionRequest` | `ApprovalRequest` | 200, 401, 403, 404, 409 | Yes | Status Mutation | No |
| `GET` | `/api/v1/approvals` | Yes | Any | Token Org | Query Params | `list[ApprovalRequest]` | 200, 401 | Yes | N/A | No |
| `GET` | `/api/v1/transactions/{request_id}` | Yes | Any | Token Org | Path Param | `dict` | 200, 401, 404 | Yes | N/A | No |
| `GET` | `/api/v1/transactions` | Yes | Any | Token Org | Query Params | `list[dict]` | 200, 401 | Yes | N/A | No |
| `GET` | `/api/v1/audit` | Yes | ADMIN, SECURITY_ANALYST | Token Org | Query Params | `dict` | 200, 401, 403 | Yes | N/A | No |
| `GET` | `/api/v1/metrics` | Yes | Any | Token Org | Query Params | `dict` | 200, 401 | No | N/A | No |
| `GET` | `/api/v1/policies` | Yes | Any | Token Org | Query Params | `dict` | 200, 401 | No | N/A | No |
| `GET` | `/api/v1/observability/summary` | Yes | ADMIN, SECURITY_ANALYST | Token Org | Query Params | `dict` | 200, 401, 403 | Yes | N/A | No |
| `GET` | `/v1/demo/run` | Yes | Any | Token Org | None | `dict` | 200, 401 | No | N/A | Yes |

---

## Authentication Review
- JWTs are generated with `HS256`, signed with `settings.jwt_secret`, and validated on each request via `get_current_user` dependency.
- Required claims: `sub` (user_id), `org` (organization_id), `role`, and `exp`. Tokens missing any of these claims or containing expired timestamps are rejected with HTTP 401.
- Tokens signed with an incorrect key or malformed structures fail validation without disclosing secret details or stack traces.

---

## RBAC Review
Matrix of enforced role access:

| Endpoint | ADMIN | SECURITY_ANALYST | APPROVER | VIEWER | Unauthenticated |
|---|---|---|---|---|---|
| `POST /api/v1/evaluate` | Allowed | Allowed | Allowed | Allowed | 401 |
| `POST /api/v1/policies/ingest` | Allowed | Allowed | 403 Forbidden | 403 Forbidden | 401 |
| `POST /api/v1/policies/retrieve` | Allowed | Allowed | Allowed | Allowed | 401 |
| `POST /api/v1/approvals/{id}/approve` | Allowed | 403 Forbidden | Allowed | 403 Forbidden | 401 |
| `POST /api/v1/approvals/{id}/deny` | Allowed | 403 Forbidden | Allowed | 403 Forbidden | 401 |
| `GET /api/v1/audit` | Allowed | Allowed | 403 Forbidden | 403 Forbidden | 401 |
| `GET /api/v1/observability/summary` | Allowed | Allowed | 403 Forbidden | 403 Forbidden | 401 |
| `GET /api/v1/transactions` | Allowed | Allowed | Allowed | Allowed | 401 |
| `GET /api/v1/transactions/{id}` | Allowed | Allowed | Allowed | Allowed | 401 |

---

## Multi-Tenancy Review
- Server-side tenant derivation: `request.organization_id` is overwritten with `user.organization_id` from the JWT token.
- IDOR Protection: Querying `/api/v1/transactions/{id}` or attempting to resolve `/api/v1/approvals/{id}/approve` for an ID belonging to another organization yields HTTP 404, never leaking resource existence across tenants.

---

## Input Validation Review
- Monetary inputs are validated by Pydantic: `amount.amount >= 0`, rejecting negative amounts at the API boundary with HTTP 422 `VALIDATION_ERROR`.
- Currency codes are normalized to 3 uppercase characters (`min_length=3, max_length=3`).
- Request schemas for ingest, retrieval, and actions accept optional `organization_id` parameters to prevent 422 errors when clients rely on server-side token derivation.

---

## Parameter Tampering Review
- Clients cannot inject arbitrary decisions (`decision: ALLOW`), risk levels, or reason codes. The evaluation endpoint executes all five evaluation stages and assigns the result directly from `DecisionEngine`.
- Client-supplied `organization_id` values in payloads or query parameters are discarded in favor of the authenticated user's organization identity.

---

## /v1/evaluate Review
- Sequential 5-stage deterministic evaluation pipeline:
  1. Authorization checks (bounds, currency, merchants, categories, countries, actions).
  2. Policy evaluation (rules, temporal versioning, RAG grounding).
  3. Intent verification (semantic similarity, keyword matching, constraints, expiration).
  4. Security evaluation (replay store, completed transactions, prompt injection, SSRF, clock skew).
  5. Risk scoring (additive weighted signals).
- Never trusts client-supplied outputs. Emits structured JSON audit records with cryptographic SHA-256 event hashes.

---

## Approval API Review
- Cryptographic binding: Freeze hash `frozen_transaction_hash` binds transaction state at creation time.
- Mutation resistance: Approving a mutated transaction marks it `CANCELLED` with `TRANSACTION_CHANGED`.
- Concurrency & state safety: Rejecting or approving an already resolved/expired approval raises HTTP 409 Conflict.

---

## Payment API Review
- `MockPaymentProvider` requires a deterministic `ALLOW` decision before authorizing.
- Authorizations are tied to unique transaction fingerprints.
- Successful payment execution records `mark_completed` in `ReplayStore` and caches the executed fingerprint, returning `DUPLICATE` on concurrent or repeat executions.

---

## Idempotency Review
- Transactions enforce composite uniqueness on `(organization_id, authorization_id, idempotency_key)`.
- Replaying the same request with the same idempotency key is flagged with `SECURITY_REPLAY_DETECTED` and denied.

---

## Error Handling Review
- Centralized exception handlers catch `HTTPException`, `StarletteHTTPException`, `RequestValidationError`, and unexpected exceptions.
- All errors return a structured JSON response:
  ```json
  {"error": {"code": "...", "message": "...", "request_id": "..."}}
  ```
- Internal stack traces, raw SQL queries, and database driver details are redacted.

---

## SSRF Review
- `SecurityService` inspects all external context URLs via `is_ssrf_risk_url`.
- Flags requests pointing to loopback addresses (`127.0.0.1`, `localhost`, `::1`), cloud metadata (`169.254.169.254`), private RFC1918 subnets, or non-HTTP schemes with `SECURITY_SSRF_RISK_DETECTED`.

---

## SQL Injection Review
- All database queries across all stores use SQLAlchemy parameterized queries (`select(...)`, `scalars(...)`, `where(...)`).
- User inputs are never formatted or concatenated directly into SQL queries.

---

## OpenAPI Review
- OpenAPI documentation matches implemented schemas.
- Route signatures and query parameters are documented with accurate types and status codes.

---

## Issues Discovered

| ID | Severity | Endpoint/Component | Issue | Status |
|---|---|---|---|---|
| **API-01** | **HIGH** | `GET /api/v1/transactions/{id}` & GET endpoints | Query parameter `organization_id` was mandatory, causing 422 if omitted even though the server derived tenant from JWT. | **RESOLVED** |
| **API-02** | **HIGH** | `POST /api/v1/payments/mock` | Did not invoke `replay_store.mark_completed()`, omitting completed transaction records upon execution. | **RESOLVED** |
| **API-03** | **MEDIUM** | `SecurityService` / Context URLs | Context URLs were not validated for internal IP ranges or SSRF targets (e.g. cloud metadata). | **RESOLVED** |
| **API-04** | **MEDIUM** | `PolicyRetrieveRequest` & `ApprovalActionRequest` | `organization_id` was required in body schemas, conflicting with server-side identity derivation. | **RESOLVED** |

---

## Security Fixes
1. Updated GET route signatures to make query `organization_id` optional, prioritizing authenticated JWT claims.
2. Integrated `replay_store.mark_completed()` into `/v1/payments/mock` upon successful execution.
3. Added `is_ssrf_risk_url()` checking private IP spaces, loopback addresses, and cloud metadata endpoints, emitting `SECURITY_SSRF_RISK_DETECTED`.
4. Made `organization_id` optional in request models (`PolicyRetrieveRequest`, `ApprovalActionRequest`, `PolicyIngestRequest`).

---

## Tests Added
Added `tests/test_api_security_contracts.py` with 7 comprehensive API security tests:
1. `test_api_security_parameter_tampering_ignored`: Verifies client-injected `decision: ALLOW` and `risk_score: 0` are discarded.
2. `test_api_security_idor_cross_tenant_transaction`: Verifies cross-tenant transaction retrieval returns 404.
3. `test_api_security_idor_cross_tenant_approval`: Verifies cross-tenant approval actions return 404.
4. `test_api_security_ssrf_internal_urls_blocked`: Verifies cloud metadata context URLs trigger DENY with `SECURITY_SSRF_RISK_DETECTED`.
5. `test_api_security_negative_amount_rejected_at_validation`: Verifies negative amounts fail validation with HTTP 422.
6. `test_api_security_safe_error_format_no_leakage`: Verifies standard error envelope without internal stack traces.
7. `test_api_security_payment_execute_marks_replay_completed`: Verifies executed payments are recorded in replay store and subsequent executions return DUPLICATE.

---

## Test Results
- **New Security Contract Suite:** `python -m pytest tests/test_api_security_contracts.py` $\rightarrow$ **7/7 PASSED** in 1.03s.
- **Full Pytest Suite:** `python -m pytest tests/ -q` $\rightarrow$ **59/59 PASSED** in 1.62s.
- **Comprehensive API Integration Suite:** `python scratch/qa_comprehensive.py` $\rightarrow$ **54/54 PASSED**.
- **Benchmark Suite:** `python scripts/run_benchmark.py` $\rightarrow$ **1000/1000 passed** (Accuracy: 1.000, False Acceptance Rate: 0.000, p95 latency: 0.58 ms).
- **Demo Script:** `python scripts/run_demo.py` $\rightarrow$ **6/6 scenarios passed**.
- **Frontend Build:** `npm run build` $\rightarrow$ **12/12 static pages compiled successfully**.

---

## Remaining Risks
1. **SSRF DNS Rebinding:** In-memory URL validation checks hostname and IP representation, but does not perform live DNS resolution with socket pinning (to avoid latency and external network calls in an airgapped/test environment).
2. **Process-Local Concurrency:** Synchronization locks remain process-local (`RLock`, `Lock`).

---

## NOT VERIFIED
- Live cloud metadata endpoint interaction in a cloud VM environment (simulated via URL pattern validation).
- Live payment processor webhooks (simulated via `MockPaymentProvider`).

---

## NOT IMPLEMENTED
- Distributed rate limiter via Redis (intentionally omitted to avoid external infrastructure).
- Hardware security module (HSM) signing for JWT secrets.
