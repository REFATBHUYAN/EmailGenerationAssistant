"""Email generation orchestrator.

Depends only on the :class:`LLMClient` and :class:`PromptStrategy` abstractions
(Dependency Inversion). The (model, strategy) pair is the unit the evaluator
compares, captured here as a named configuration.
"""
from __future__ import annotations

from dataclasses import dataclass

from .llm.base import LLMClient
from .models.schemas import EmailRequest
from .prompting.advanced_strategy import AdvancedStrategy
from .prompting.base import PromptStrategy


@dataclass(frozen=True)
class GeneratorConfig:
    """A comparable configuration: a display name, a model id, and a strategy."""

    name: str
    model: str
    strategy: PromptStrategy


class EmailGenerator:
    def __init__(self, client: LLMClient) -> None:
        self._client = client

    def generate(self, request: EmailRequest, config: GeneratorConfig) -> str:
        system, user = config.strategy.build(request)
        raw = self._client.complete(model=config.model, system=system, user=user)
        # Advanced strategy wraps its output; strip the markers if present.
        if isinstance(config.strategy, AdvancedStrategy):
            return AdvancedStrategy.extract(raw)
        return raw
