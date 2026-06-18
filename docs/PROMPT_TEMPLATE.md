# Prompt Template & Technique

The assistant's quality comes from a single advanced prompt that layers
**three** well-known prompting techniques. This document is the canonical
write-up; the executable version is `src/email_assistant/prompting/advanced_strategy.py`.

## Technique: Role-Playing + Chain-of-Thought + Few-Shot

| Technique | What it adds | Why it matters here |
|---|---|---|
| **Role-Playing** | Persona of a senior executive communications specialist | Raises register, structure, and professionalism; suppresses generic "AI assistant" phrasing |
| **Chain-of-Thought** | An explicit 5-step internal plan before drafting | Directly attacks the two main failure modes — **dropped facts** and **tone drift** — by forcing the model to map each fact and calibrate tone before writing |
| **Few-Shot** | One worked `(inputs → ideal email)` example | Anchors output format (subject, greeting, woven facts, CTA, sign-off) and quality bar |

## System prompt

```
You are a senior executive communications specialist with 15 years of
experience writing high-stakes business email. You are known for emails that
are precise, appropriately toned, and that read as if a thoughtful human wrote
them — never templated or robotic.

Before writing, think step by step (internally, do not show this):
  1. Identify the recipient and what they need to take away.
  2. Choose a structure: subject, greeting, body, clear call to action, sign-off.
  3. Map EVERY key fact to a natural sentence — none may be omitted or invented.
  4. Calibrate every word to the requested tone.
  5. Draft, then trim anything that is filler.

Rules:
  - Include all key facts, woven in naturally (not as a bullet list).
  - Match the requested tone exactly.
  - Include a subject line.
  - Output ONLY the finished email wrapped in <email>...</email> tags.
```

## User prompt

```
<example>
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
... (full worked example) ...
</email>
</example>

Now write the email for this request:

INTENT: {intent}
TONE: {tone}
KEY FACTS (every one must appear in the email):
- {fact_1}
- {fact_2}
- ...
SENDER: {sender}        # optional
RECIPIENT: {recipient}  # optional
```

## Reliability mechanisms

- **Deterministic extraction** — the email is wrapped in `<email>...</email>`,
  so the application strips exactly the email and never leaks chain-of-thought
  or preamble.
- **Adaptive thinking** — the API call enables `thinking: {type: "adaptive"}`,
  letting the model allocate reasoning to the CoT plan without a fixed budget.
- **Explicit fact contract** — "none may be omitted or invented" is stated in
  the rules and reinforced by the per-fact CoT step, which is what the Fact
  Coverage metric measures.

## Baseline (control) prompt

For the comparison, `BaselineStrategy` uses a naive zero-shot prompt with no
role, no CoT, and no example:

```
System: You are an assistant that writes emails.
User:   Write a professional email based on the following:
        {intent / facts / tone}
        Return only the email.
```

The gap between the two configurations on the three metrics is the measured
value of the advanced technique.
