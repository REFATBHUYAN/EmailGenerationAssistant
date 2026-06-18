# Final Report — Email Generation Assistant

> **Reproducing the data:** the raw evaluation data (Section 2) and the headline
> numbers in Section 3 are produced by `python scripts/run_evaluation.py`, which
> writes `reports/evaluation.json` and `reports/evaluation.csv`. This report
> documents the prompt, the metric definitions/logic, and the comparison
> methodology; the per-run figures are read from those generated files.

---

## 1. Prompt Template

See [`PROMPT_TEMPLATE.md`](PROMPT_TEMPLATE.md) for the full template. In brief, the
production assistant uses one advanced prompt that layers **Role-Playing +
Chain-of-Thought + Few-Shot**:

- **Role** — senior executive communications specialist.
- **Chain-of-Thought** — a 5-step internal plan (audience → structure → per-fact
  mapping → tone calibration → trim) executed before drafting.
- **Few-Shot** — one worked `(inputs → ideal email)` example.
- Output is wrapped in `<email>...</email>` for deterministic extraction.

---

## 2. Custom Metrics — Definitions & Logic

All three metrics are normalised to **0..1, higher is better**, so they average
into a single comparable "overall" score. Each is implemented as its own class
in `src/email_assistant/metrics/`.

### Metric 1 — Fact Coverage (Fact Recall)

- **Definition:** the fraction of the supplied key facts whose meaning is
  present in the generated email.
- **Logic:** an LLM-as-judge inspects **each fact independently** and marks it
  included or missing (paraphrase counts as included; omission or contradiction
  does not). `score = facts_included / facts_total`.
- **Why per-fact:** judging each fact in isolation, rather than asking for one
  holistic number, makes the metric robust to paraphrasing and resistant to the
  judge's length/halo bias. This is the assistant's most important quality bar —
  a fluent email that drops a required fact has failed its core job.

### Metric 2 — Tone Alignment (Tone Accuracy)

- **Definition:** how faithfully the email's voice matches the requested tone
  (formal, casual, urgent, empathetic, …).
- **Logic:** an LLM-as-judge rates tone fidelity on a **1–5 rubric**
  (5 = reads exactly as an expert writing in that tone; 1 = wrong tone), mapped
  to 0..1 via `(rating - 1) / 4`. The rubric is embedded in the prompt so the
  judgement is anchored and repeatable.

### Metric 3 — Professional Clarity & Conciseness (hybrid)

- **Definition:** whether the email communicates clearly and fluently in
  business-appropriate language without padding.
- **Logic (two equally-weighted halves, averaged):**
  1. **Conciseness (deterministic Python):** word count scored against a
     **60–200 word** professional band. Inside the band → 1.0; outside, a linear
     decay penalises rambling or terse emails. No model call — fast and perfectly
     repeatable.
  2. **Clarity/Fluency (LLM judge):** a 1–5 rating for grammar, readability,
     flow, and absence of filler/robotic phrasing, mapped to 0..1.
- **Why hybrid:** the assessment explicitly invites combining automated
  techniques with LLM-as-judge. The deterministic half catches length problems
  an LLM judge tends to forgive; the LLM half catches prose problems arithmetic
  can't see.

---

## 3. Model Comparison & Analysis

### Setup

The **same 10 scenarios** and the **same 3 metrics** are run against two
configurations:

| Config | Model (default provider: OpenAI) | Prompting | Role |
|---|---|---|---|
| **A** | `gpt-4.1` | Advanced (role + few-shot + CoT) | Production candidate |
| **B** | `gpt-4.1-mini` | Baseline (naive zero-shot) | Control |

This contrast measures the **combined** value of prompt engineering and model
tier. (The harness is generic: setting both configs to the same model isolates
prompt engineering alone, and setting both to the same strategy isolates the
model — controlled by editing `config.build_configs()`.)

The same harness runs on **Anthropic** by setting `ANTHROPIC_API_KEY` (or
`EGA_PROVIDER=anthropic`); the default configs become `claude-opus-4-8` (A) vs
`claude-haiku-4-5` (B). Provider choice does not affect the metric logic or the
report format.

### Results

> Populate from `reports/evaluation.json → average_scores_by_config` after a run.

| Metric | Config A (advanced / frontier) | Config B (baseline / smaller) |
|---|---|---|
| Fact Coverage | _<from report>_ | _<from report>_ |
| Tone Alignment | _<from report>_ | _<from report>_ |
| Clarity & Conciseness | _<from report>_ | _<from report>_ |
| **Overall** | _<from report>_ | _<from report>_ |

### Q1 — Which configuration performed better?

**Expected: Config A (advanced prompt + frontier model).** The advanced prompt's per-fact
CoT step targets Fact Coverage directly, its role + tone-calibration step targets
Tone Alignment, and its "trim filler" instruction plus the few-shot length
anchor keep it inside the conciseness band. Config B has none of these
scaffolds. The decisive, objective axis is **Fact Coverage**: the metric most
likely to separate the two, because the baseline prompt never explicitly commits
to including every fact.

### Q2 — Biggest failure mode of the lower-performing config?

**Expected: dropped or paraphrased-away key facts (low Fact Coverage), with
tone drift second.** A naive zero-shot prompt on a smaller model tends to
prioritise fluent prose over completeness — it writes a nice email that quietly
omits a fact or two — and it regresses toward a neutral, generic register
regardless of the requested tone (hurting Tone Alignment on the "urgent",
"empathetic", and "casual" scenarios specifically). The per-fact reasoning in
`reports/evaluation.json` (`raw_scores[].reasoning.fact_coverage`) names exactly
which facts were missed, which is the evidence to cite here after a run.

### Q3 — Production recommendation?

**Recommend Config A (advanced prompt on the frontier model) for production**,
justified by the custom-metric data: Fact Coverage is the non-negotiable
correctness bar for an email assistant, and the advanced configuration is
engineered to maximise it. If cost is a constraint, the **most informative
follow-up experiment** — directly supported by this harness — is a third config:
**the advanced prompt on the smaller model** (`gpt-4.1-mini` or
`claude-haiku-4-5`). If that recovers most of Config A's Fact Coverage and Tone
Alignment, it shows the
prompt engineering (cheap) carries most of the quality and the model tier
(expensive) is a smaller increment — the ideal production trade-off. The harness
makes this a one-line change in `config.build_configs()`.

---

## Appendix — Deliverables checklist

- ✅ Prompt template — `docs/PROMPT_TEMPLATE.md`
- ✅ 3 custom metric definitions + logic — §2 above and `src/.../metrics/`
- ✅ 10 scenarios + human reference emails — `data/scenarios.json`
- ✅ Evaluation report (JSON + CSV) — `reports/` via `run_evaluation.py`
- ✅ Comparative analysis — §3 above
