"""Report writers.

Turns the list of :class:`ScenarioEvaluation` into the structured deliverables
required by the assessment: a JSON file (metric definitions + raw scores +
averages) and a flat CSV of raw per-scenario scores.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from typing import Dict, List, Sequence

from ..metrics.base import Metric
from ..models.schemas import ScenarioEvaluation


def _averages_by_config(
    evals: Sequence[ScenarioEvaluation], metric_names: Sequence[str]
) -> Dict[str, Dict[str, float]]:
    sums: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
    counts: Dict[str, int] = defaultdict(int)
    for e in evals:
        counts[e.config_name] += 1
        for s in e.scores:
            sums[e.config_name][s.metric] += s.score
        sums[e.config_name]["overall"] += e.overall
    out: Dict[str, Dict[str, float]] = {}
    for config, n in counts.items():
        out[config] = {m: round(sums[config][m] / n, 4) for m in list(metric_names) + ["overall"]}
    return out


def write_json(
    path: str, evals: Sequence[ScenarioEvaluation], metrics: Sequence[Metric]
) -> None:
    metric_names = [m.name for m in metrics]
    payload = {
        "metric_definitions": {m.name: m.definition for m in metrics},
        "average_scores_by_config": _averages_by_config(evals, metric_names),
        "raw_scores": [
            {
                "scenario_id": e.scenario_id,
                "config": e.config_name,
                "overall": round(e.overall, 4),
                "metrics": {s.metric: s.score for s in e.scores},
                "reasoning": {s.metric: s.reasoning for s in e.scores},
                "email": e.email,
            }
            for e in evals
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def write_csv(
    path: str, evals: Sequence[ScenarioEvaluation], metrics: Sequence[Metric]
) -> None:
    metric_names = [m.name for m in metrics]
    header = ["scenario_id", "config", *metric_names, "overall"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for e in evals:
            by_name = {s.metric: s.score for s in e.scores}
            writer.writerow(
                [e.scenario_id, e.config_name, *[by_name.get(m, "") for m in metric_names],
                 round(e.overall, 4)]
            )


def print_summary(
    evals: Sequence[ScenarioEvaluation], metrics: Sequence[Metric]
) -> Dict[str, Dict[str, float]]:
    metric_names = [m.name for m in metrics]
    averages = _averages_by_config(evals, metric_names)
    print("\n=== AVERAGE SCORES BY CONFIGURATION ===")
    cols = [*metric_names, "overall"]
    print(f"{'config':<32}" + "".join(f"{c:>20}" for c in cols))
    for config, scores in averages.items():
        print(f"{config:<32}" + "".join(f"{scores[c]:>20.4f}" for c in cols))
    return averages
