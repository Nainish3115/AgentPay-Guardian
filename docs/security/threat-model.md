# Threat Model

Method: STRIDE plus AI-agent-specific threats.

## Assets

- User authorization and intent
- Organization policies
- Agent identity and permissions
- Transaction requests
- Payment provider references
- Policy chunks and embeddings
- Decision evidence
- Audit hashes

## Threat Actors

- Malicious user
- Compromised user account
- Malicious merchant
- Compromised agent
- Malicious webpage or document
- Compromised tool or MCP server
- Malicious sub-agent/A2A peer
- External attacker
- Insider

## Initial Threats

| Threat | Attack path | Impact | Detection | Mitigation | Residual risk |
|---|---|---|---|---|---|
| Authorization bypass | Agent changes merchant/category after mandate | Unauthorized spend | Scope mismatch | Deterministic authorization binding | Bad upstream identity proofing |
| Prompt injection | Webpage tells agent to ignore user budget | Intent drift | Untrusted content patterns | Trust model and security checks | Novel injections may evade patterns |
| Replay | Reuse same idempotency key/authorization | Duplicate payment | Replay store/DB unique key | Idempotency binding | Multi-region race until DB enforced |
| Merchant substitution | Authorized merchant changed | Funds to wrong merchant | Merchant constraint failure | Allowed merchant checks | Merchant aliases need normalization |
| Cross-tenant retrieval | Policy chunks leak across orgs | Data breach | Tenant tests | Mandatory organization filters | Query bugs in future retrievers |
| RAG poisoning | Malicious policy-like document ingested | Bad evidence | Source metadata and approval workflow | Versioned policies, trusted document sources | Insider upload risk |
| Excessive agency | LLM emits allow-like text | Unauthorized execution | Decision schema | LLM cannot set final decision | Adapter bugs |

