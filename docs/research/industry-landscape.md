# Industry Landscape

Last reviewed: 2026-09-01.

## What Already Exists

AP2, P3P, Visa Intelligent Commerce, and Mastercard Agent Pay all converge on the idea that agentic commerce needs delegated authorization, scoped credentials, payment-token controls, agent recognition, receipts, and auditability. They solve important protocol and payment-execution problems, but they do not remove the need for an enterprise decision layer that continuously compares original intent, agent plan, final transaction, organizational policy, source trust, and behavior.

OAuth 2.0 BCP/RFC 9700, FIDO2/passkeys, MCP authorization, and A2A provide identity, delegated access, transport authorization, and agent communication patterns. They are ingredients for secure agent systems, not a complete financial decision engine.

## What AP2 Solves

Google's AP2 defines a security protocol for agent-performed payments using signed mandates and receipts. It separates roles such as shopping agent, credential provider, merchant, merchant payment processor, and trusted surface. The AP2 spec says validation for roles must happen in deterministic code, which strongly matches Guardian's design principle.

AP2's mandate model is especially useful for proof of user consent and binding checkout/payment evidence. Guardian should be able to ingest AP2 artifacts later, verify signatures and bindings, and use them as evidence.

## What P3P Solves

Pine Labs P3P is an HTTP-native protocol for agent-to-agent payment flows. It includes service discovery, order/challenge/payment flows, delegated mandates, non-replayable bounded tokens, status tracking, and verifiable receipts. It is valuable for execution and receipt exchange, especially in Pine Labs-supported rails such as UPI ReservePay and cards.

Guardian should treat P3P as an optional payment adapter, not the core authorization brain.

## What Payment Providers Solve

Payment providers, networks, and processors solve credential handling, tokenization, payment authorization, capture, settlement, chargeback/dispute flows, fraud tools, and network compliance. Visa and Mastercard are building agent recognition, tokenization, consent, and agentic commerce rails at network scale.

Guardian should not duplicate credential vaulting, card storage, payment aggregation, settlement, or regulated PSP responsibilities.

## What Fraud Systems Solve

Fraud systems analyze transaction risk, identity signals, device/account behavior, merchant risk, and chargeback patterns. Mastercard Decision Intelligence and similar products are complementary. They are not usually designed to prove that an AI agent's final action still matches a specific user instruction after exposure to untrusted contexts.

## What AgentPay Guardian Should Solve

Guardian's useful layer remains:

- Validate delegated authorization and scope against the exact transaction.
- Bind original user intent to agent plan, product/action, merchant, amount, geography, category, and context provenance.
- Enforce organizational policies deterministically.
- Detect untrusted-context influence, prompt injection, replay, merchant substitution, category drift, velocity anomalies, and confused-deputy risks.
- Produce evidence-backed ALLOW, DENY, or HUMAN_APPROVAL_REQUIRED decisions.
- Maintain a tamper-evident audit trail across decisions.
- Provide a policy/RAG layer that grounds policy evidence without letting the LLM invent citations.

## What AgentPay Guardian Should Not Attempt

Guardian should not:

- Move money or hold balances.
- Store raw card numbers, CVV, or payment credentials.
- Become a UPI/payment network clone.
- Replace AP2/P3P/payment-provider execution protocols.
- Claim regulatory compliance or production-grade security without audits.
- Let an LLM independently authorize financial execution.

## Key Answer: What Remains Valuable Above AP2/P3P?

AP2 and P3P can prove that a mandate/payment token is scoped and cryptographically valid. Guardian adds value by deciding whether the mandate should be used for this transaction at this time, after checking organizational policy, semantic intent, context trust, behavioral anomalies, replay state, merchant/category drift, and evidence quality. In short: protocols can carry consent and execution artifacts; Guardian evaluates whether using those artifacts is still safe and legitimate.

