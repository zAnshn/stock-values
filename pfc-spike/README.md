# pfc-spike — prospective meta-reasoning ablation

> **Status: finished and archived.** The findings are written up in [`../PAPER.md`](../PAPER.md).
> [`results/REPORT.md`](results/REPORT.md) is the original verdict on the scaffold ablation, and
> [`POSTMORTEM.md`](POSTMORTEM.md) covers what the machinery got right and wrong.

A **spike, not a product.** It tests one thesis: does an agent that performs explicit,
prospective search over *problem framings* — generating candidate frameworks,
evaluating them, committing only past an evidence threshold, and logging falsifiable
predictions — make measurably better decisions than a plain frontier-model prompt?

The deliverable is a **kill-or-confirm verdict**, in [`results/REPORT.md`](results/REPORT.md).

## The ablation ladder

Each rung adds exactly one mechanism, so a delta is attributable.

| Condition | Mechanism added | Cortical analog |
|---|---|---|
| **C0** | none — plain prompt | — |
| **C1** | explicit framework construction (named axes, exclusions, filled model shown) | frontal model-building |
| **C2** | + evidence accumulation over ≥3 candidate frameworks, commit past a margin | drift-diffusion |
| **C3** | + adversarial critique in a separate context, then defend/repair/switch | competing populations |
| **C4** | + expected vs unexpected uncertainty, forcing frame revision on surprise | ACh / NE modulation |

Every condition must end with a concrete recommendation, 1–3 falsifiable predictions
with numeric confidence, and a "what would change my mind" trigger. **C0 is asked for
this but never forced** — its compliance rate is itself a result.

## Layout

```
config.yaml            single source of truth: models, cap, toggles
DESIGN.md              resolutions and forced deviations from the brief  <- read this
SCHEMAS.md             frozen interface contract between components
cases/                 18 ex-ante decision cases (6 per tier S/M/H)
cases/ground_truth/    outcomes — never visible to conditions
conditions/            C0..C4 pipelines; all prompts in conditions/prompts/
judge/                 normalization, rubric, pairwise, ground-truth scorer, analysis
harness/               model transport, caching, cost cap, runner
results/               raw JSONL, analysis.json, REPORT.md
human_eval/            6 blinded cases for the owner to rank by hand
```

Three components were built by **mutually blind** subagents: the case author never saw
the conditions, the condition engineer never saw the ground truths, the judge engineer
never saw the condition implementations. `scripts/check_isolation.py` enforces this
mechanically rather than trusting the instruction.

## Setup

```bash
python -m venv .venv && ./.venv/Scripts/python.exe -m pip install pyyaml
```

The model transport is the **Claude CLI** (`claude -p`), driven by the owner's
subscription — there is no `ANTHROPIC_API_KEY` on this machine. It needs a
long-lived token for subprocess use:

```bash
claude setup-token
```

If `ANTHROPIC_API_KEY` is ever set, the client switches to the SDK automatically and
regains real temperature and seed control (see `DESIGN.md` §2 for what that costs us).

## Running

```bash
python scripts/check_isolation.py
```

```bash
python -m harness.runner --dry-run
```

```bash
python -m harness.runner --tiers S
```

```bash
python -m harness.runner
```

```bash
python -m judge.judge --mode all && python -m judge.ground_truth_scorer && python -m judge.analyze
```

Everything is **resumable and cached** by content hash: an interrupted run continues
where it stopped, and an unchanged `(condition, case, sample)` cell is never re-billed.
The hard cost cap (`budget.hard_cap_usd`, default USD 25) is checked before every call;
on breach the run stops and the report is generated from partial data and labelled so.

Use `--provider mock` to exercise the entire pipeline deterministically at zero cost.

## What is in here beyond the original spike

| Directory | |
|---|---|
| `procedures/` | Eight decision procedures implemented as executable modules (RCF, real options, pre-mortem, prospect-theory detector, decision quality, take-the-best, robust decision making, value-focused thinking) |
| `cases_ttb/` | 90 generated cases with **assigned** feature profiles - the dictated truth that made a 623-point extraction-accuracy measurement possible |
| `scripts/run_g1_flip.py` | G1: the $1 decision-flip probe |
| `scripts/run_g2_gates.py` | G2: manufacturing gates E1-E5 |
| `scripts/run_g3_screen.py` | G3: quality screen, five arms including the randomised anchoring control |
| `results/cost_summary.json` | Full accounting per provider and model, preserved after the raw transport logs were excluded from the archive |

## Reading the results

`results/analysis.json` holds every number with its `n`. `results/REPORT.md` interprets
them against the kill/confirm criteria. Two things to check before believing any delta:

1. **`variance_swamps_deltas`** — with n=2 samples and no temperature control, within-
   condition spread may exceed between-condition differences. If it does, that is the
   finding.
2. **The leakage audit** — outputs are rewritten into a fixed template before judging so
   scaffolding is not visually obvious. If normalization systematically shifted scores,
   the blinding damaged the measurement. Reported either way.
