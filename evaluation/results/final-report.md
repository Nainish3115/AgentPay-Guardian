# Evaluation Report

Status: initial foundation report generated after Phase 1 foundation verification.

Verification run on 2026-09-01:

- Backend tests: 9 passed, 0 failed.
- Demo scenarios: 6 executed.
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

Known limitations:

- RAG ingestion/retrieval is currently in-memory with local hashed embeddings; pgvector persistence is documented but not yet implemented.
- Risk model is transparent heuristic baseline, not a trained sklearn model yet.
- Frontend is scaffolded and still needs API integration hardening.
- Database schema exists as SQL but migrations/Alembic are not yet implemented.
