# Security Architecture

Guardian uses defense in depth:

- Deterministic authorization before payment execution.
- Deterministic policy rules for hard constraints.
- LLM/semantic systems treated as advisory and schema-validated.
- Tenant filtering on policy/RAG data.
- Idempotency and replay detection.
- Trust levels for user instruction, organization policy, agent instruction, trusted tools, untrusted webpages, merchant content, external documents, MCP outputs, and A2A messages.
- Tamper-evident audit records.
- No secrets in source control.

## Auth Direction

The API is designed for JWT/OAuth-compatible authentication. RFC 9700 and MCP authorization guidance point toward PKCE, sender-constrained tokens where possible, resource/audience binding, short-lived access tokens, refresh-token rotation, and exact redirect URI validation.

## Payment Boundary

The prototype only uses `MockPaymentProvider`. Real integrations must keep payment credentials inside PCI-compliant providers or network token systems.

