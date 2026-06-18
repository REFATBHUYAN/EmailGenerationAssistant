"""Interactive demo: generate a single email from the command line.

Usage:
    python scripts/generate_email.py \
        --intent "Follow up after meeting" \
        --tone formal \
        --fact "We agreed to finish by Friday" \
        --fact "I'll send notes tomorrow"
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from email_assistant import config  # noqa: E402
from email_assistant.generator import EmailGenerator  # noqa: E402
from email_assistant.models.schemas import EmailRequest  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description="Generate a professional email.")
    p.add_argument("--intent", required=True)
    p.add_argument("--tone", required=True)
    p.add_argument("--fact", action="append", default=[], dest="facts",
                   help="Repeat for each key fact.")
    p.add_argument("--sender", default=None)
    p.add_argument("--recipient", default=None)
    args = p.parse_args()

    request = EmailRequest(
        intent=args.intent, key_facts=args.facts, tone=args.tone,
        sender=args.sender, recipient=args.recipient,
    )
    provider = config.resolve_provider()
    generator = EmailGenerator(config.build_client(provider))
    # Config A is the advanced strategy on the provider's generator model.
    cfg = config.build_configs(provider)[0]
    print(generator.generate(request, cfg))


if __name__ == "__main__":
    main()
