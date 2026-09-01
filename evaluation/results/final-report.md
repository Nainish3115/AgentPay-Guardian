# Evaluation Report

Status: initial foundation report generated after Phase 1 foundation verification.

Verification run on 2026-09-01:

- Backend tests: 27 passed, 0 failed.
- Demo scenarios: 6 executed.
- Benchmark: 1,000 cases, 100.0% synthetic scenario accuracy, 0.0% false acceptance rate.
- Benchmark latency: p50 0.31 ms, p95 0.51 ms, p99 0.66 ms.
- Synthetic data generator: generated 100,000 transactions with seed 42.
- Frontend audit: 0 vulnerabilities after dependency install.
- Frontend production build: passed.
- Live backend health check: passed.
- Live demo API check: passed.
- Live frontend HTTP check: passed.
- Live policy RAG ingest/retrieve check: passed.

Current automated tests cover:

- Legitimate laptop purchase -> ALLOW
- Amount exceeds authorization -> DENY
- Gaming laptop semantic drift -> HUMAN_APPROVAL_REQUIRED
- Untrusted prompt injection -> DENY
- Replay attack -> DENY
- Audit hash chaining
- Cross-tenant policy filtering
- Tenant-filtered policy retrieval
- Grounded policy evidence retrieval
- Intent hash binding
- Approval transaction-freeze invalidation
- Concurrent replay duplicate detection
- Cross-tenant transaction, approval, and audit access filtering

Known limitations:

- RAG ingestion/retrieval has an implemented PostgreSQL/pgvector store path and an in-memory test/demo fallback. Live pgvector verification is pending because Docker/PostgreSQL is not available on PATH in this environment.
- Risk model is transparent heuristic baseline, not a trained sklearn model yet.
- Frontend is scaffolded and still needs API integration hardening.
- Database schema exists as SQL but migrations/Alembic are not yet implemented.
