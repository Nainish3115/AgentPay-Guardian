# Payment Integration

The default provider is `MockPaymentProvider`.

Real integrations should be added through a `PaymentProvider` adapter boundary. AP2/P3P artifacts should be verification inputs and payment execution envelopes, not replacements for Guardian's policy/intent/risk decision.

Credentials must be optional and configured through environment variables. The core demo must run at zero cost without external payment accounts.

