"""LLM abstraction (Dependency Inversion).

Higher layers (generator, metrics) depend on this interface, not on the
Anthropic SDK directly. Swapping providers or mocking in tests means writing a
new implementation of LLMClient, nothing else changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMClient(ABC):
    """A minimal text-in / text-out (and structured-out) chat interface."""

    @abstractmethod
    def complete(self, *, model: str, system: str, user: str, max_tokens: int = 1500) -> str:
        """Return the model's text response."""

    @abstractmethod
    def parse(
        self, *, model: str, system: str, user: str, schema: Type[T], max_tokens: int = 1000
    ) -> T:
        """Return a validated instance of ``schema`` (structured output)."""
