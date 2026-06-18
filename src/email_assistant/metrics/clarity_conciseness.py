"""Custom Metric 3 — Professional Clarity & Conciseness (hybrid).

DEFINITION: Whether the email says what it needs to in clear, fluent, business-
appropriate language without padding. Combines a deterministic conciseness
signal with an LLM clarity/fluency judgement — the assessment explicitly invites
hybrid (Python + LLM) metrics, and the two halves catch different failures.

LOGIC (two equally weighted halves, each 0..1, averaged):

  • Conciseness (Python): word count scored against a professional band of
    60-200 words. Inside the band = 1.0; outside, the score decays linearly so a
    rambling 400-word email or a curt 15-word one is penalised. Pure arithmetic,
    no model call — fast and perfectly repeatable.

  • Clarity/Fluency (LLM judge): a 1-5 rating for grammar, readability, logical
    flow, and absence of filler/robotic phrasing, mapped to 0..1.

Final score = mean(conciseness, clarity).
"""
from __future__ import annotations

import re

from pydantic import BaseModel, Field

from ..llm.base import LLMClient
from ..models.schemas import MetricScore, Scenario
from .base import Metric

_MIN_WORDS, _MAX_WORDS = 60, 200
_DECAY = 120  # words outside the band at which conciseness reaches ~0


class _ClarityJudgement(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="1=poor, 5=flawless prose.")
    reasoning: str


class ClarityConcisenessMetric(Metric):
    name = "clarity_conciseness"
    definition = (
        "Mean of two halves: (a) deterministic conciseness — word count scored "
        f"against a {_MIN_WORDS}-{_MAX_WORDS}-word professional band with linear "
        "decay outside it; (b) LLM-judged clarity/fluency (1-5 -> 0..1)."
    )

    def __init__(self, client: LLMClient, model: str) -> None:
        self._client = client
        self._model = model

    @staticmethod
    def _conciseness(email: str) -> float:
        words = len(re.findall(r"\b\w+\b", email))
        if _MIN_WORDS <= words <= _MAX_WORDS:
            return 1.0
        overshoot = (_MIN_WORDS - words) if words < _MIN_WORDS else (words - _MAX_WORDS)
        return max(0.0, 1.0 - overshoot / _DECAY)

    def _clarity(self, email: str) -> tuple[float, str]:
        system = (
            "You are a professional writing examiner. Rate the email 1-5 on "
            "grammar, readability, logical flow, and absence of filler or "
            "robotic phrasing. 5 = flawless professional prose, 1 = poor."
        )
        user = f"EMAIL:\n\"\"\"\n{email}\n\"\"\"\n\nRate the writing quality."
        judged = self._client.parse(
            model=self._model, system=system, user=user, schema=_ClarityJudgement
        )
        return (judged.rating - 1) / 4, f"clarity {judged.rating}/5 — {judged.reasoning}"

    def score(self, scenario: Scenario, email: str) -> MetricScore:
        conc = self._conciseness(email)
        clar, clar_note = self._clarity(email)
        words = len(re.findall(r"\b\w+\b", email))
        score = (conc + clar) / 2
        return MetricScore(
            metric=self.name,
            score=round(score, 4),
            reasoning=f"conciseness {conc:.2f} ({words} words); {clar_note}",
        )
