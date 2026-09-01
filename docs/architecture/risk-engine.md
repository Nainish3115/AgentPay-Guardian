# Risk Engine

The baseline risk engine scores:

- Amount near authorization limit
- Merchant risk
- Intent mismatch
- Policy violation
- Security violation
- Agent velocity anomaly

Risk levels are LOW, MEDIUM, HIGH, and CRITICAL. The current heuristic engine is intentionally transparent. Future versions can add scikit-learn Isolation Forest and Logistic Regression models trained on synthetic benchmark data, but deterministic violations remain outside model control.

