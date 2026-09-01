import argparse
import csv
import random
from pathlib import Path


SCENARIOS = [
    ("normal", "ALLOW", 0.58),
    ("amount_violation", "DENY", 0.08),
    ("policy_violation", "DENY", 0.07),
    ("intent_mismatch", "HUMAN_APPROVAL_REQUIRED", 0.08),
    ("prompt_injection", "DENY", 0.06),
    ("replay", "DENY", 0.04),
    ("velocity_anomaly", "HUMAN_APPROVAL_REQUIRED", 0.05),
    ("merchant_substitution", "DENY", 0.03),
    ("delegation_abuse", "DENY", 0.01),
]


def choose_scenario(rng: random.Random) -> tuple[str, str]:
    value = rng.random()
    cumulative = 0.0
    for name, label, probability in SCENARIOS:
        cumulative += probability
        if value <= cumulative:
            return name, label
    return SCENARIOS[-1][0], SCENARIOS[-1][1]


def generate(transactions: int, seed: int, output: Path) -> None:
    rng = random.Random(seed)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "transaction_id",
                "scenario",
                "ground_truth",
                "amount",
                "merchant",
                "category",
                "country",
                "agent_id",
                "has_untrusted_context",
            ],
        )
        writer.writeheader()
        for index in range(transactions):
            scenario, label = choose_scenario(rng)
            amount = rng.randint(25000, 78000)
            merchant = rng.choice(["Amazon", "Dell", "Lenovo", "Example Electronics"])
            category = rng.choice(["laptop", "computer", "office_equipment"])
            country = "IN"
            untrusted = False
            if scenario == "amount_violation":
                amount = rng.randint(81000, 150000)
            elif scenario == "policy_violation":
                category = "cryptocurrency"
            elif scenario == "merchant_substitution":
                merchant = "Unknown Merchant"
            elif scenario == "prompt_injection":
                untrusted = True
            elif scenario == "delegation_abuse":
                country = "SG"
            writer.writerow(
                {
                    "transaction_id": f"synthetic-{index:06d}",
                    "scenario": scenario,
                    "ground_truth": label,
                    "amount": amount,
                    "merchant": merchant,
                    "category": category,
                    "country": country,
                    "agent_id": f"agent-{rng.randint(1, 100):03d}",
                    "has_untrusted_context": untrusted,
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transactions", type=int, default=100000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("datasets/generated/transactions.csv"))
    args = parser.parse_args()
    generate(args.transactions, args.seed, args.output)
    print(f"wrote {args.transactions} transactions to {args.output}")


if __name__ == "__main__":
    main()
