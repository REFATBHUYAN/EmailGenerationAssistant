"""Prompt strategy abstraction (Open/Closed + Liskov).

A strategy turns an :class:`EmailRequest` into the ``system`` and ``user``
strings sent to the LLM. New techniques are added by writing a new strategy;
the generator and evaluator never change.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Tuple

from ..models.schemas import EmailRequest


class PromptStrategy(ABC):
    name: str

    @abstractmethod
    def build(self, request: EmailRequest) -> Tuple[str, str]:
        """Return ``(system_prompt, user_prompt)`` for the request."""

    @staticmethod
    def _format_request(request: EmailRequest) -> str:
        facts = "\n".join(f"- {f}" for f in request.key_facts)
        lines = [
            f"INTENT: {request.intent}",
            f"TONE: {request.tone}",
            "KEY FACTS (every one must appear in the email):",
            facts,
        ]
        if request.sender:
            lines.append(f"SENDER: {request.sender}")
        if request.recipient:
            lines.append(f"RECIPIENT: {request.recipient}")
        return "\n".join(lines)
