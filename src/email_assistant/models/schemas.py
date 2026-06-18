"""Domain models shared across the system.

These are plain data containers (Pydantic) with no behaviour, so every layer
can depend on them without creating coupling between layers.
"""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class EmailRequest(BaseModel):
    """The three inputs the assistant must turn into an email."""

    intent: str = Field(..., description="Core purpose of the email.")
    key_facts: List[str] = Field(
        ..., description="Bullet points that MUST appear in the final email."
    )
    tone: str = Field(..., description="Desired style, e.g. formal, casual, urgent.")
    sender: Optional[str] = Field(None, description="Optional sender name/role.")
    recipient: Optional[str] = Field(None, description="Optional recipient name/role.")


class Scenario(BaseModel):
    """A test case: an input request plus the ideal human-written output."""

    id: str
    name: str
    request: EmailRequest
    reference_email: str


class GenerationResult(BaseModel):
    """An email produced by one model+strategy configuration for one scenario."""

    scenario_id: str
    config_name: str
    email: str


class MetricScore(BaseModel):
    """The result of scoring one email on one metric (always normalised 0..1)."""

    metric: str
    score: float = Field(..., ge=0.0, le=1.0)
    reasoning: str = ""


class ScenarioEvaluation(BaseModel):
    """All metric scores for one generated email."""

    scenario_id: str
    config_name: str
    email: str
    scores: List[MetricScore]

    @property
    def overall(self) -> float:
        if not self.scores:
            return 0.0
        return sum(s.score for s in self.scores) / len(self.scores)
