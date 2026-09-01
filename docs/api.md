# API

## `GET /health`

Returns service status.

## `POST /v1/evaluate`

Evaluates a proposed agent financial action.

Response includes:

- Decision
- Reason codes
- Authorization result
- Policy result
- Intent result
- Security result
- Risk score and signals
- Evidence
- Audit hash

## `POST /v1/payments/mock`

Evaluates and executes through the mock payment provider only if the decision is `ALLOW`.

## `GET /v1/demo/run`

Runs built-in demo scenarios and returns decision summaries.

## `POST /v1/policies/ingest`

Ingests Markdown policy text into tenant-scoped policy chunks.

## `POST /v1/policies/retrieve`

Retrieves tenant-filtered policy evidence for a query. Evidence includes stored source text, section, policy id, policy version, and relevance score.
