"""Evaluation engine.

Runs every scenario through every generator configuration, scores each result
on every metric, and returns structured evaluations. It knows nothing about the
concrete strategies, models, or metrics — they are injected — so it stays a
thin, stable orchestration layer (Single Responsibility).
"""
from __future__ import annotations

from typing import List, Sequence

from ..generator import EmailGenerator, GeneratorConfig
from ..metrics.base import Metric
from ..models.schemas import Scenario, ScenarioEvaluation


class Evaluator:
    def __init__(self, generator: EmailGenerator, metrics: Sequence[Metric]) -> None:
        self._generator = generator
        self._metrics = list(metrics)

    def run(
        self, scenarios: Sequence[Scenario], configs: Sequence[GeneratorConfig]
    ) -> List[ScenarioEvaluation]:
        results: List[ScenarioEvaluation] = []
        for config in configs:
            for scenario in scenarios:
                email = self._generator.generate(scenario.request, config)
                scores = [m.score(scenario, email) for m in self._metrics]
                results.append(
                    ScenarioEvaluation(
                        scenario_id=scenario.id,
                        config_name=config.name,
                        email=email,
                        scores=scores,
                    )
                )
                print(
                    f"  [{config.name}] {scenario.id}: "
                    f"overall={sum(s.score for s in scores) / len(scores):.3f}"
                )
        return results
