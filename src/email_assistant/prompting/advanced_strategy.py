"""Advanced strategy: Role-Playing + Few-Shot + Chain-of-Thought.

Three techniques are layered to maximise output quality and reliability:

1. ROLE-PLAYING — the system prompt casts the model as an expert executive
   communications writer, which raises register, structure, and professionalism.
2. CHAIN-OF-THOUGHT — the model is instructed to silently plan (audience,
   structure, fact placement, tone) before writing. This reduces dropped facts
   and tone drift. The plan stays in the model's reasoning; only the email is
   emitted.
3. FEW-SHOT — one worked example shows the exact transformation from
   (intent + facts + tone) to a finished email, anchoring format and quality.

The final email is wrapped in <email>...</email> markers so the caller can
extract it deterministically without any reasoning leaking into the output.
"""
from __future__ import annotations

from typing import Tuple

from ..models.schemas import EmailRequest
from .base import PromptStrategy

_ROLE = (
    "You are a senior executive communications specialist with 15 years of "
    "experience writing high-stakes business email. You are known for emails "
    "that are precise, appropriately toned, and that read as if a thoughtful "
    "human wrote them — never templated or robotic."
)

# A single high-quality few-shot example (input -> ideal output).
_FEW_SHOT = """<example>
INPUT
INTENT: Follow up after a sales discovery call
TONE: warm but professional
KEY FACTS:
- We discussed the Q3 rollout timeline
- I will send the pricing sheet by Friday
- Proposing a technical demo next week

OUTPUT
<email>
Subject: Great speaking with you — next steps

Hi Jordan,

Thank you for taking the time to talk through your goals today. I really enjoyed
the conversation, especially digging into your Q3 rollout timeline.

As promised, I'll have the pricing sheet over to you by Friday so you have
everything you need to review internally. In the meantime, I'd love to set up a
technical demo next week to show the platform in action — I think it will make
the rollout plan feel a lot more concrete.

Would early next week work for a 30-minute session? Happy to fit around your
calendar.

Best regards,
Alex
</email>
</example>"""


class AdvancedStrategy(PromptStrategy):
    name = "advanced_role_fewshot_cot"

    def build(self, request: EmailRequest) -> Tuple[str, str]:
        system = (
            f"{_ROLE}\n\n"
            "Before writing, think step by step (internally, do not show this):\n"
            "  1. Identify the recipient and what they need to take away.\n"
            "  2. Choose a structure: subject, greeting, body, clear call to action, sign-off.\n"
            "  3. Map EVERY key fact to a natural sentence — none may be omitted or invented.\n"
            "  4. Calibrate every word to the requested tone.\n"
            "  5. Draft, then trim anything that is filler.\n\n"
            "Rules:\n"
            "  - Include all key facts, woven in naturally (not as a bullet list).\n"
            "  - Match the requested tone exactly.\n"
            "  - Include a subject line.\n"
            "  - Output ONLY the finished email wrapped in <email>...</email> tags."
        )
        user = (
            f"{_FEW_SHOT}\n\n"
            "Now write the email for this request:\n\n"
            f"{self._format_request(request)}"
        )
        return system, user

    @staticmethod
    def extract(raw: str) -> str:
        """Pull the email out of the <email>...</email> markers (forgiving)."""
        start, end = raw.find("<email>"), raw.rfind("</email>")
        if start != -1 and end != -1 and end > start:
            return raw[start + len("<email>") : end].strip()
        return raw.strip()
