# Intent Verification

The intent layer compares:

- Original user instruction
- Agent plan
- Actual transaction
- Items
- Authorization scope
- Policy
- Transaction context

The first implementation extracts a structured `Intent` with amount, currency, categories, required attributes, forbidden attributes, purpose, object, and confidence. It then applies deterministic comparison rules and marks unclear semantic drift as `AMBIGUOUS` for human approval.

Future work will add local LLM structured extraction, embedding-based similarity, and a ground-truth benchmark. Those outputs will remain advisory and schema-validated.

