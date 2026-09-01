# Intent Verification

The intent layer compares:

- Original user instruction
- Agent plan
- Actual transaction
- Items
- Authorization scope
- Policy
- Transaction context

The current implementation extracts a structured `Intent` with purpose, object, category, amount, currency, merchant/geography constraints, time/frequency placeholders, required attributes, forbidden attributes, quantity, quality requirements, approval requirements, expiration, confidence, and canonical `intent_hash`.

It then applies deterministic comparison rules, structured attribute comparison, and local hashed-embedding similarity. Explicit integrity or amount/currency violations produce `MISMATCH`; unclear semantic drift is `AMBIGUOUS` for human approval.

Future work will add local LLM structured extraction, embedding-based similarity, and a ground-truth benchmark. Those outputs will remain advisory and schema-validated.
