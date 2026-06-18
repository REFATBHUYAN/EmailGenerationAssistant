"""Metric abstraction (Interface Segregation + Open/Closed).

Every metric exposes a stable surface: a ``name``, a human-readable
``definition`` (its logic, surfaced in the evaluation report), and a ``score``
method that returns a normalised :class:`MetricScore` (0..1, higher is better).

Adding a fourth metric means writing one class — the evaluator iterates over
whatever list of metrics it is given.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models.schemas import MetricScore, Scenario


class Metric(ABC):
    name: str
    definition: str

    @abstractmethod
    def score(self, scenario: Scenario, email: str) -> MetricScore:
        """Score ``email`` for ``scenario`` on a 0..1 scale."""
