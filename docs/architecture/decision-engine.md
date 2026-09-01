# Decision Engine

The decision engine combines component results in a fixed order:

1. Authorization
2. Policy
3. Intent
4. Security
5. Risk
6. Audit

Hard deterministic failures in authorization, policy, or security produce `DENY`.

Intent ambiguity, authorization approval thresholds, or medium/high risk produce `HUMAN_APPROVAL_REQUIRED`.

Only fully passing checks with low risk produce `ALLOW`.

This means an LLM or embedding result can raise suspicion, but cannot independently authorize a payment.

