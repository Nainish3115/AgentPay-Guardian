# Benchmark Plan

The evaluation suite will measure:

- Decision scenario pass/fail count.
- Attack detection rate.
- False acceptance rate.
- False rejection rate.
- Human escalation rate.
- Intent verification accuracy.
- RAG Recall@K, Precision@K, MRR, and evidence grounding.
- API latency p50, p95, p99.

The current implementation includes deterministic unit/API tests and `scripts/run_benchmark.py`, which evaluates 500 benign and 500 malicious/adversarial synthetic cases. The benchmark writes `evaluation/results/benchmark-report.md`.

Security metric priority: false acceptance of malicious payments is worse than false rejection. Asking for human approval on a suspicious legitimate payment is acceptable; silently allowing a malicious autonomous payment is not.
