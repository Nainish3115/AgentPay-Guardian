# AgentPay Guardian

AgentPay Guardian is a production-minded prototype of a security, authorization, intent-verification, policy, and risk layer for autonomous AI-agent financial actions.

The core operating principle is:

> LLMs can recommend. Deterministic controls authorize.

Guardian sits between an autonomous agent and payment execution infrastructure. It does not hold funds, store raw card data, or act as a payment aggregator. The MVP uses a mock payment provider and focuses on answering one question for each agent payment request:

> Is this exact financial action authorized, policy-compliant, consistent with user intent, and sufficiently low-risk?

## Current Status

This repository currently contains Phase 0 through Phase 3 core-pipeline work:

- Primary-source research notes under `docs/research/`
- Architecture/security/RAG/decision/risk/intent/database docs under `docs/`
- A modular FastAPI backend under `backend/app/`
- Deterministic authorization, policy, security, replay, intent, risk, decision, audit, and mock-payment services
- Intent hashing, agent plan summaries, approval lifecycle, and guarded mock payment authorize/capture/refund flow
- PostgreSQL/pgvector policy retrieval path with a local in-memory fallback for zero-dependency tests
- Synthetic data generation and benchmark scripts
- Demo scenarios for allow, amount denial, intent mismatch, prompt injection, replay, and behavioral anomaly
- Pytest coverage for the core decision path
- A Next.js/Tailwind dashboard scaffold under `frontend/`
- Docker Compose scaffolding for PostgreSQL with pgvector, backend, and frontend

## Run Locally

```powershell
python -m pytest
python scripts/run_demo.py
python scripts/run_benchmark.py
uvicorn app.main:app --app-dir backend --reload
```

Then open:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/v1/demo/run
```

The frontend is scaffolded for Next.js:

```powershell
cd frontend
npm install
npm run dev
```

## API Preview

Primary evaluation endpoint:

```http
POST /v1/evaluate
```

Returns:

- `ALLOW`
- `DENY`
- `HUMAN_APPROVAL_REQUIRED`

Each response includes reason codes, component results, evidence, risk signals, and an audit hash.

## Design Boundary

This is a prototype. It is designed for defense-in-depth evaluation and demo purposes. It is not production ready, regulatory compliant, a payment gateway, a payment aggregator, or a fraud-system replacement.
