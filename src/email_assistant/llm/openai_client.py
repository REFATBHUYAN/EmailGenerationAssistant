"""OpenAI implementation of :class:`LLMClient`.

Provided as an alternative provider — the rest of the system is unchanged
because everything depends on the :class:`LLMClient` interface, not on any SDK.
Uses the official ``openai`` SDK; structured output uses the Chat Completions
``parse`` helper with a Pydantic schema (OpenAI Structured Outputs).
"""
from __future__ import annotations

from typing import Type, TypeVar

from pydantic import BaseModel

from .base import LLMClient

T = TypeVar("T", bound=BaseModel)


class OpenAIClient(LLMClient):
    def __init__(self, client=None) -> None:
        # Imported lazily so the package works with only `anthropic` installed.
        from openai import OpenAI

        # A bare client resolves OPENAI_API_KEY from the environment.
        self._client = client or OpenAI()

    def complete(self, *, model: str, system: str, user: str, max_tokens: int = 1500) -> str:
        resp = self._client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    def parse(
        self, *, model: str, system: str, user: str, schema: Type[T], max_tokens: int = 1000
    ) -> T:
        # `parse` moved from `client.beta.chat.completions` to
        # `client.chat.completions` across SDK versions — support both.
        completions = self._client.chat.completions
        parse_fn = getattr(completions, "parse", None) or self._client.beta.chat.completions.parse
        resp = parse_fn(
            model=model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format=schema,
        )
        return resp.choices[0].message.parsed
