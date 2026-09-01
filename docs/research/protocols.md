# Protocol Notes

## AP2

Use AP2 mandates and receipts as future evidence artifacts. Guardian should verify signature, schema version, checkout/payment hash binding, expiration, and role responsibilities before using the artifact in decisioning.

## P3P

Use P3P as an optional HTTP-native payment adapter where credentials and sandbox access are available. Keep mock payments as the default.

## OAuth/FIDO

Use OAuth 2.0 BCP/RFC 9700 guidance for PKCE, sender-constrained tokens, resource/audience binding, refresh-token rotation, and short-lived credentials. Use FIDO2/passkeys for phishing-resistant human approval and step-up authentication in later phases.

## MCP

MCP tools should be treated as scoped resources. Tokens must be audience-bound and never passed through to downstream services. MCP tool outputs are context with provenance and trust level, not user authorization.

## A2A

A2A messages can carry delegated work between opaque agents. Guardian should treat A2A input as agent-originated context unless backed by trusted user authorization evidence.

