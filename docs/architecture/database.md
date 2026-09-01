# Database Architecture

The target database is PostgreSQL with pgvector. The initial schema lives in `database/schema.sql`.

## Design Principles

- Multi-tenant from the first table: tenant-owned records carry `organization_id`.
- Payment data is minimized: no raw card number, CVV, or payment credentials.
- Policies are versioned via `policies` and `policy_versions`.
- Policy evidence is stored as chunks with metadata and optional pgvector embeddings.
- Idempotency is enforced with `UNIQUE (organization_id, authorization_id, idempotency_key)`.
- Decisions are immutable records linked to transactions.
- Audit logs are append-only and hash chained per organization.

## Important Indexes

- Transactions by organization and timestamp.
- Transactions by agent and authorization.
- Transactions by merchant.
- Decisions by decision and timestamp.
- Audit logs by organization/entity.
- Policy chunk metadata through GIN.

## Audit Hash Chain

The prototype uses:

```text
event_hash = sha256(previous_event_hash + payload_hash + event metadata + timestamp)
```

This makes unauthorized alteration detectable if a verifier has a trusted copy of the latest hash. It is not a blockchain and does not prevent deletion by a database administrator without additional controls such as WORM storage, external notarization, or SIEM export.

