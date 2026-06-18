# Email Generation Assistant

A working prototype that generates professional emails from three inputs —
**Intent**, **Key Facts**, and **Tone** — using Claude, plus a custom
evaluation harness that scores output quality on three tailored metrics and
compares two model/prompting configurations.

Built for the AI Engineer assessment. Emphasis on clean architecture (SOLID),
an advanced and documented prompting technique, and a reproducible,
metric-driven evaluation.

---

## What it does

1. **Generate** — turn `(intent, key_facts, tone)` into a finished, professional
   email.
2. **Evaluate** — run 10 scenarios through the assistant and score every email
   on 3 custom metrics (Fact Coverage, Tone Alignment, Clarity & Conciseness).
3. **Compare** — score a second configuration (cheaper model + naive prompt) on
   the same scenarios and metrics, and report which wins and why.

---

## Architecture (SOLID)

```
src/email_assistant/
├── models/schemas.py        # Plain data models (EmailRequest, Scenario, scores)
├── llm/
│   ├── base.py              # LLMClient interface  ........ Dependency Inversion
│   ├── anthropic_client.py  # Anthropic implementation
│   └── openai_client.py     # OpenAI implementation (interchangeable)
├── prompting/
│   ├── base.py              # PromptStrategy interface  ... Open/Closed, Liskov
│   ├── advanced_strategy.py # Role-play + Few-shot + CoT  (the documented technique)
│   └── baseline_strategy.py # Zero-shot control
├── metrics/
│   ├── base.py              # Metric interface  .......... Interface Segregation
│   ├── fact_coverage.py     # Custom Metric 1
│   ├── tone_alignment.py    # Custom Metric 2
│   └── clarity_conciseness.py # Custom Metric 3 (hybrid Python + LLM)
├── generator.py             # Orchestrates client + strategy
├── evaluation/
│   ├── evaluator.py         # Runs scenarios x configs x metrics
│   └── report.py            # Writes JSON + CSV, prints summary
└── config.py                # Composition root (wiring + env overrides)
```

**Why this shape:** the `generator`, `evaluator`, and `metrics` depend only on
abstractions (`LLMClient`, `PromptStrategy`, `Metric`). Swapping the model,
adding a prompting technique, or adding a fourth metric is a new class — no
existing file changes (Open/Closed). The Anthropic SDK appears in exactly one
file, so the system is testable with a mock client and portable to another
provider.

---

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then add OPENAI_API_KEY or ANTHROPIC_API_KEY
```

**Either provider works.** Set `OPENAI_API_KEY` *or* `ANTHROPIC_API_KEY`. The
provider is chosen by `EGA_PROVIDER` (`auto` | `openai` | `anthropic`); `auto`
(the default) uses whichever key is present (**OpenAI wins** if both are set).
This is possible because every layer depends on the `LLMClient` interface, not
on a specific SDK — `config.build_client()` returns the right implementation.

Models are configurable via env vars (see `.env.example`). Defaults are
provider-specific:

| Role | OpenAI default | Anthropic default |
|---|---|---|
| `EGA_GENERATOR_MODEL` | `gpt-4.1` | `claude-opus-4-8` |
| `EGA_JUDGE_MODEL` | `gpt-4.1` | `claude-opus-4-8` |
| `EGA_BASELINE_MODEL` | `gpt-4.1-mini` | `claude-haiku-4-5` |

---

## Run

**Generate a single email:**

```bash
python scripts/generate_email.py \
  --intent "Follow up after the budget meeting" \
  --tone formal \
  --fact "We approved the Q3 budget" \
  --fact "I will share the slides tomorrow" \
  --fact "Next review is on the 15th"
```

**Run the full evaluation (10 scenarios x 2 configs x 3 metrics):**

```bash
python scripts/run_evaluation.py
```

Outputs:
- `reports/evaluation.json` — metric definitions, raw scores, averages, and
  every generated email.
- `reports/evaluation.csv` — flat raw scores for all scenarios.
- A comparison table printed to the console.

---

## The advanced prompting technique

`AdvancedStrategy` layers three techniques (full write-up in
[`docs/PROMPT_TEMPLATE.md`](docs/PROMPT_TEMPLATE.md)):

- **Role-Playing** — casts the model as a senior executive communications
  specialist to raise register and professionalism.
- **Chain-of-Thought** — instructs an internal plan (audience → structure →
  fact placement → tone calibration) before writing, which reduces dropped
  facts and tone drift.
- **Few-Shot** — one worked `(inputs → ideal email)` example anchors format and
  quality.

The finished email is wrapped in `<email>...</email>` markers so it can be
extracted deterministically with no reasoning leaking into the output.

---

## The three custom metrics

| Metric | Focus | How it's scored |
|---|---|---|
| **Fact Coverage** | Fact Recall | LLM judges each key fact present/absent → included/total |
| **Tone Alignment** | Tone Accuracy | LLM rates tone fidelity 1-5 against a rubric → (r-1)/4 |
| **Clarity & Conciseness** | Conciseness + Fluency | Hybrid: deterministic word-count band + LLM clarity 1-5 |

All metrics are normalised to 0..1 (higher is better). Full definitions and
logic live in the metric source files and in
[`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md).

---

## Deliverables map

| Assessment requirement | Where |
|---|---|
| Prompt template | `docs/PROMPT_TEMPLATE.md`, `src/.../advanced_strategy.py` |
| 3 custom metric definitions + logic | `docs/FINAL_REPORT.md`, `src/.../metrics/` |
| 10 scenarios + human reference emails | `data/scenarios.json` |
| Evaluation report (JSON/CSV) | `reports/` (generated by `run_evaluation.py`) |
| Model comparison & analysis | `docs/FINAL_REPORT.md` (Section 3) |

---

## Testing without an API key

The pipeline is fully decoupled from the SDK via the `LLMClient` interface, so
it can be driven end-to-end with a mock client — useful for CI and for
validating the report shape without spending tokens.
# EmailGenerationAssistant
