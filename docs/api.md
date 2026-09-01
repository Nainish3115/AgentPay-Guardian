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

