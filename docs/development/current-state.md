# Current State Audit

Last audited: 2026-09-01.

## Genuinely Implemented

- FastAPI backend with `/v1` and `/api/v1` evaluation endpoints.
- Deterministic authorization checks for tenant, user, agent, amount, currency, merchant, category, country, action, and validity window.
- Machine-readable policy constraints with version/effective-date selection.
- Policy evidence retrieval interface with tenant filtering.
- PostgreSQL/pgvector code path for policy chunks, plus in-memory test store.
- Intent extraction, canonical intent hash, and intent-vs-action verification.
- Agent plan model that stores safe summaries rather than chain-of-thought.
- External context provenance with source type, trust level, origin, timestamp, and content hash.
- Security checks for replay/idempotency, completed transaction replay, context hash mismatch, prompt-injection indicators, and clock skew.
- Risk scoring feature baseline for amount, merchant risk, intent, policy, security, and velocity.
- Mock payment provider with authorize, capture, refund, duplicate capture, and decision-bound execution.
- Approval lifecycle with pending/approved/denied/expired/cancelled states and transaction-change invalidation.
- Tamper-evident in-memory audit hash chain with verification.
- Next.js dashboard scaffold.
- Docker Compose and SQL schema for PostgreSQL/pgvector.
- Unit and API tests for the core path.

## Scaffolded

- Alembic is configured with an initial schema migration, but it has not been run against a live PostgreSQL database in this environment.
- SQLAlchemy models exist for core entities but are not yet used by all services.
- Frontend is a dashboard shell; detailed pages are still pending.
- CI is configured but not executed remotely from this environment.

## Mocked Or Simulated

- Payment execution is fully mocked.
- Agent behavior and product search are simulated in demo fixtures.
- Risk scoring is heuristic, not trained ML.
- LLM extraction is not used yet; intent extraction is deterministic and schema-validating.
- Human approval is in-memory.
- Audit/replay stores are in-memory.

## In-Memory

- Default RAG store unless `PolicyRAGService` is initialized with a PostgreSQL URL.
- Approval requests.
- Replay state.
- Audit log.
- Demo transaction history.

## Should Be Replaced Next

- Move audit, replay, approval, policy documents, and transaction state into PostgreSQL.
- Run and verify Alembic migrations against PostgreSQL with pgvector.
- Persist policy chunks and use pgvector retrieval in the live app configuration.
- Add real transaction records and cross-tenant database access tests.
- Add trained or calibrated risk models only after benchmark data proves value.

## Should Remain Mocked For MVP

- External payment provider by default.
- AP2/P3P integrations until credentials/sandboxes are available.
- LLM providers as optional adapters, with deterministic controls retaining authority.

