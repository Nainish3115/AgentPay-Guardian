# Architecture Overview

AgentPay Guardian is a modular monolith. The API boundary is FastAPI, while domain logic is kept in independent services that can later be separated.

## Core Flow

1. Agent submits `POST /v1/evaluate`.
2. Authorization service validates tenant, user, agent, amount, merchant, category, country, action, currency, and expiration.
3. Policy service retrieves tenant-filtered policy evidence and evaluates deterministic structured rules.
4. Intent service extracts and verifies user intent against the actual transaction.
5. Security service checks replay, trust boundaries, prompt injection indicators, and timestamp sanity.
6. Risk service scores amount, merchant, policy, intent, security, and behavior signals.
7. Decision engine returns ALLOW, DENY, or HUMAN_APPROVAL_REQUIRED with evidence.
8. Audit service appends a hash-chained audit event.
9. Payment adapter executes only after ALLOW.

## Initial Modules

- `app.domain`: Pydantic schemas and enums.
- `app.services.authorization`: deterministic delegated authorization.
- `app.services.policy`: deterministic policy evaluation.
- `app.services.intent`: intent extraction and comparison.
- `app.services.security`: prompt-injection, replay, and trust-boundary checks.
- `app.services.risk`: baseline heuristic risk engine, ready for sklearn models.
- `app.services.audit`: append-only hash-chain audit log.
- `app.services.payments`: mock payment provider.
- `app.services.approvals`: human approval lifecycle with transaction-hash freezing.
- `app.services.ingestion`: policy document parsing and ingestion.
- `app.services.rag`: in-memory and PostgreSQL/pgvector policy retrieval.
- `app.demo`: synthetic procurement scenarios.

## Future Separability

Policy, RAG, risk, audit, and payment adapters are interface-shaped modules. They can move to independent services only after scale or ownership boundaries justify it.
