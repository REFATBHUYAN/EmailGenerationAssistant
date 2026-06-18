"""Baseline strategy: simple zero-shot instruction.

This is the control case in the model comparison. It isolates the value added
by the advanced strategy: same model, same inputs, naive prompt.
"""
from __future__ import annotations

from typing import Tuple

from ..models.schemas import EmailRequest
from .base import PromptStrategy


class BaselineStrategy(PromptStrategy):
    name = "baseline_zero_shot"

    def build(self, request: EmailRequest) -> Tuple[str, str]:
        system = "You are an assistant that writes emails."
        user = (
            "Write a professional email based on the following:\n\n"
            f"{self._format_request(request)}\n\n"
            "Return only the email."
        )
        return system, user
