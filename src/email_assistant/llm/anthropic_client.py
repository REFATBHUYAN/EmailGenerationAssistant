"""Anthropic implementation of :class:`LLMClient`.

Uses the official ``anthropic`` SDK. Adaptive thinking is enabled (recommended
for Claude 4.6+); structured output uses ``messages.parse`` with a Pydantic
schema so the judge metrics always get valid, typed JSON back.
"""
from __future__ import annotations

from typing import Type, TypeVar

import anthropic
from pydantic import BaseModel

from .base import LLMClient

T = TypeVar("T", bound=BaseModel)


class AnthropicClient(LLMClient):
    def __init__(self, client: anthropic.Anthropic | None = None) -> None:
        # A bare client resolves ANTHROPIC_API_KEY from the environment.
        self._client = client or anthropic.Anthropic()

    def complete(self, *, model: str, system: str, user: str, max_tokens: int = 1500) -> str:
        resp = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in resp.content if b.type == "text").strip()

    def parse(
        self, *, model: str, system: str, user: str, schema: Type[T], max_tokens: int = 1000
    ) -> T:
        resp = self._client.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=schema,
        )
        return resp.parsed_output
