"""Custom Metric 1 — Fact Coverage (Fact Recall).

DEFINITION: The fraction of the supplied key facts that are present in the
generated email, judged semantically (a fact counts if its meaning is conveyed,
even if paraphrased). This is the single most important quality bar for this
assistant: a beautiful email that drops a required fact has failed its job.

LOGIC: An LLM-as-judge inspects each key fact independently and marks it
included or missing. Score = (facts included) / (total facts). Judging each
fact in isolation, rather than asking for one holistic number, makes the metric
robust to paraphrase and resistant to the judge's length/halo bias.
"""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from ..llm.base import LLMClient
from ..models.schemas import MetricScore, Scenario
from .base import Metric


class _FactVerdict(BaseModel):
    fact: str
    included: bool
    note: str = Field("", description="Brief justification.")


class _FactCoverageJudgement(BaseModel):
    verdicts: List[_FactVerdict]


class FactCoverageMetric(Metric):
    name = "fact_coverage"
    definition = (
        "Fraction of required key facts present in the email, judged "
        "semantically per-fact by an LLM. Score = included / total."
    )

    def __init__(self, client: LLMClient, model: str) -> None:
        self._client = client
        self._model = model

    def score(self, scenario: Scenario, email: str) -> MetricScore:
        facts = scenario.request.key_facts
        if not facts:
            return MetricScore(metric=self.name, score=1.0, reasoning="No facts required.")

        fact_lines = "\n".join(f"- {f}" for f in facts)
        system = (
            "You are a meticulous fact-checking auditor. For each fact, decide "
            "whether its meaning is present in the email. Paraphrase counts as "
            "present; an omitted or contradicted fact does not."
        )
        user = (
            f"KEY FACTS:\n{fact_lines}\n\n"
            f"EMAIL:\n\"\"\"\n{email}\n\"\"\"\n\n"
            "Return a verdict for every fact."
        )
        judged = self._client.parse(
            model=self._model, system=system, user=user, schema=_FactCoverageJudgement
        )
        included = sum(1 for v in judged.verdicts if v.included)
        total = len(judged.verdicts) or len(facts)
        missing = [v.fact for v in judged.verdicts if not v.included]
        score = included / total
        reasoning = f"{included}/{total} facts present."
        if missing:
            reasoning += " Missing: " + "; ".join(missing)
        return MetricScore(metric=self.name, score=round(score, 4), reasoning=reasoning)
