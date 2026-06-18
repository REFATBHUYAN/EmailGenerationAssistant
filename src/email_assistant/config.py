"""Composition root.

Centralises wiring (which provider, which models, which strategies, which
metrics) so the rest of the code stays free of construction details.

Provider selection:
  * EGA_PROVIDER = anthropic | openai  forces a provider.
  * EGA_PROVIDER = auto (default)      picks whichever API key is present
                                       (OpenAI wins if both are set).

Model defaults are provider-specific and individually overridable via
EGA_GENERATOR_MODEL / EGA_JUDGE_MODEL / EGA_BASELINE_MODEL (see .env.example).
"""
from __future__ import annotations

import json
import os
from typing import List

from dotenv import load_dotenv

from .generator import GeneratorConfig
from .llm.base import LLMClient
from .metrics.base import Metric
from .metrics.clarity_conciseness import ClarityConcisenessMetric
from .metrics.fact_coverage import FactCoverageMetric
from .metrics.tone_alignment import ToneAlignmentMetric
from .models.schemas import Scenario
from .prompting.advanced_strategy import AdvancedStrategy
from .prompting.baseline_strategy import BaselineStrategy

load_dotenv()

# Sensible per-provider defaults (frontier model for generation+judging,
# smaller model as the baseline-comparison config).
_DEFAULTS = {
    "anthropic": {
        "generator": "claude-opus-4-8",
        "judge": "claude-opus-4-8",
        "baseline": "claude-haiku-4-5",
    },
    "openai": {
        "generator": "gpt-4.1",
        "judge": "gpt-4.1",
        "baseline": "gpt-4.1-mini",
    },
}


def resolve_provider(*, require_key: bool = True) -> str:
    """Decide which provider to use. See module docstring for the rules."""
    explicit = os.getenv("EGA_PROVIDER", "auto").lower()
    if explicit in ("anthropic", "openai"):
        return explicit
    # OpenAI is the default provider — it wins when both keys are present.
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if require_key:
        raise RuntimeError(
            "No API key found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY "
            "(or set EGA_PROVIDER explicitly)."
        )
    return "openai"  # harmless default when only model names are needed


def _model(kind: str, provider: str) -> str:
    """Model id for a role, env-override first, then provider default."""
    return os.getenv(f"EGA_{kind.upper()}_MODEL", _DEFAULTS[provider][kind])


def build_client(provider: str | None = None) -> LLMClient:
    """Construct the LLM client for the resolved (or given) provider."""
    provider = provider or resolve_provider()
    if provider == "openai":
        from .llm.openai_client import OpenAIClient

        return OpenAIClient()
    from .llm.anthropic_client import AnthropicClient

    return AnthropicClient()


def build_metrics(client: LLMClient, provider: str | None = None) -> List[Metric]:
    """The three custom metrics, each judged by the provider's judge model."""
    provider = provider or resolve_provider(require_key=False)
    judge = _model("judge", provider)
    return [
        FactCoverageMetric(client, judge),
        ToneAlignmentMetric(client, judge),
        ClarityConcisenessMetric(client, judge),
    ]


def build_configs(provider: str | None = None) -> List[GeneratorConfig]:
    """The two configurations compared by Section 3 of the assessment.

    Model A — advanced prompt engineering (role + few-shot + CoT) on a frontier
              model. This is the production candidate.
    Model B — the SAME inputs with a naive zero-shot prompt on a smaller, cheaper
              model. The contrast measures the combined value of prompt
              engineering + model tier.
    """
    provider = provider or resolve_provider(require_key=False)
    return [
        GeneratorConfig(
            f"A_advanced_{_model('generator', provider)}",
            _model("generator", provider),
            AdvancedStrategy(),
        ),
        GeneratorConfig(
            f"B_baseline_{_model('baseline', provider)}",
            _model("baseline", provider),
            BaselineStrategy(),
        ),
    ]


def load_scenarios(path: str) -> List[Scenario]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [Scenario(**item) for item in raw]
