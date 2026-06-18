"""Run the full evaluation: 10 scenarios x 2 configurations x 3 metrics.

Writes reports/evaluation.json and reports/evaluation.csv, and prints the
average-score comparison table.

Usage:
    python scripts/run_evaluation.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from email_assistant import config  # noqa: E402
from email_assistant.evaluation.evaluator import Evaluator  # noqa: E402
from email_assistant.evaluation.report import (  # noqa: E402
    print_summary,
    write_csv,
    write_json,
)
from email_assistant.generator import EmailGenerator  # noqa: E402

HERE = os.path.dirname(__file__)
SCENARIOS = os.path.join(HERE, "..", "data", "scenarios.json")
REPORTS = os.path.join(HERE, "..", "reports")


def main() -> None:
    provider = config.resolve_provider()
    client = config.build_client(provider)
    scenarios = config.load_scenarios(SCENARIOS)
    configs = config.build_configs(provider)
    metrics = config.build_metrics(client, provider)

    print(f"Provider: {provider}")
    print(f"Evaluating {len(scenarios)} scenarios x {len(configs)} configs "
          f"x {len(metrics)} metrics...\n")

    evaluator = Evaluator(EmailGenerator(client), metrics)
    results = evaluator.run(scenarios, configs)

    json_path = os.path.join(REPORTS, "evaluation.json")
    csv_path = os.path.join(REPORTS, "evaluation.csv")
    write_json(json_path, results, metrics)
    write_csv(csv_path, results, metrics)
    print_summary(results, metrics)

    print(f"\nWrote {json_path}")
    print(f"Wrote {csv_path}")


if __name__ == "__main__":
    main()
