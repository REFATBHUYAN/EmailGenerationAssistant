"""Custom Metric 2 — Tone Alignment (Tone Accuracy).

DEFINITION: How faithfully the email's voice matches the requested tone
(e.g. formal, casual, urgent, empathetic). Tone is what makes generated email
feel appropriate vs. off-putting, so it is scored on its own axis.

LOGIC: An LLM-as-judge rates tone fidelity on a 1-5 ordinal scale against a
fixed rubric (5 = indistinguishable from an expert writing in that tone;
1 = wrong tone). The score is mapped linearly to 0..1 via (rating - 1) / 4.
The rubric is embedded in the prompt so the judgement is anchored and
repeatable rather than a free-floating opinion.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from ..llm.base import LLMClient
from ..models.schemas import MetricScore, Scenario
from .base import Metric


class _ToneJudgement(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="1=wrong tone, 5=perfect tone.")
    reasoning: str


class ToneAlignmentMetric(Metric):
    name = "tone_alignment"
    definition = (
        "LLM-judged fidelity of the email's voice to the requested tone, rated "
        "1-5 against a fixed rubric and mapped to 0..1 via (rating-1)/4."
    )

    _RUBRIC = (
        "5 = reads exactly as an expert writing in the requested tone; "
        "4 = clearly the right tone, minor slips; "
        "3 = roughly right but inconsistent; "
        "2 = noticeably off; "
        "1 = wrong tone entirely."
    )

    def __init__(self, client: LLMClient, model: str) -> None:
        self._client = client
        self._model = model

    def score(self, scenario: Scenario, email: str) -> MetricScore:
        system = (
            "You are an expert editor judging tone. Apply this rubric strictly:\n"
            f"{self._RUBRIC}"
        )
        user = (
            f"REQUESTED TONE: {scenario.request.tone}\n\n"
            f"EMAIL:\n\"\"\"\n{email}\n\"\"\"\n\n"
            "Rate how well the email matches the requested tone."
        )
        judged = self._client.parse(
            model=self._model, system=system, user=user, schema=_ToneJudgement
        )
        score = (judged.rating - 1) / 4
        return MetricScore(
            metric=self.name,
            score=round(score, 4),
            reasoning=f"Tone rating {judged.rating}/5. {judged.reasoning}",
        )
