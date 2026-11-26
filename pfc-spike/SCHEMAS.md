# SCHEMAS.md — frozen interface contract

Owned by the orchestrator. **Subagent B (conditions) and Subagent C (judging) both
build against this file and never read each other's code.** If either needs a change,
it must ask the orchestrator rather than edit unilaterally. All artifacts are JSONL,
one JSON object per line, UTF-8, appended atomically under a lock.

Paths are relative to repo root `pfc-spike/`.

---

## 1. `cases/<ID>.json` — produced by Subagent A, read by B

```json
{
  "id": "H03",
  "tier": "H",
  "domain": "B2B SaaS pricing",
  "case_text": "250-450 words, ex-ante only",
  "trap_type": "false_precision",
  "contamination_risk_note": "...",
  "created_by": "subagent_a",
  "seed": 7301
}
```

`tier` ∈ `{"S","M","H"}`. `trap_type` ∈ `{"false_precision","buy_information",null,<other string>}`.
**This file contains no outcome information.** Enforced by `scripts/check_isolation.py`.

## 2. `cases/ground_truth/<ID>.json` — produced by A, read ONLY by `judge/`

Never read by `conditions/` or `harness/`. See `DESIGN.md` §4.

```json
{
  "id": "H03",
  "ground_truth": {
    "outcome": "...", "key_insight": "one sentence",
    "correct_framing": "...", "wrong_framing": "...",
    "decision_quality_notes": "...", "avoidance_test": "yes/no question"
  },
  "source_kind": "public postmortem (paraphrased)",
  "mutation_log": "..."
}
```

---

## 3. `results/raw/runs.jsonl` — **B writes, C reads**

The central handoff. One record per `(case_id, condition, sample_idx)`.

```json
{
  "run_id": "sha256 hex, 16 chars, of (case_id|condition|sample_idx|model|prompt_version)",
  "case_id": "H03",
  "tier": "H",
  "condition": "C2",
  "sample_idx": 0,
  "model": "claude-opus-5",
  "prompt_version": "v1",
  "final_output": "the condition's complete final answer, raw markdown, verbatim",
  "n_calls": 3,
  "cost_usd": 0.1234,
  "latency_ms": 45210,
  "error": null,
  "meta": {
    "forced_commit": false,
    "n_candidate_frameworks": 3,
    "chosen_framework_name": "...",
    "margin_over_runner_up": 1.5,
    "n_rounds": 1,
    "critique_outcome": "defended|repaired|switched|null",
    "uncertainty_class": "expected|unexpected|null",
    "framework_revised": false
  },
  "trace": [
    {"step":"candidates","model":"claude-opus-5","system":"...","prompt":"...",
     "response":"...","cost_usd":0.04,"latency_ms":15000,"cached":false}
  ]
}
```

Rules B must honour:
- `final_output` is the **raw, unedited** final answer. Never post-processed, never
  repaired, never trimmed. C computes compliance from it.
- `meta` keys not applicable to a condition are `null` (C0 has all-null meta).
- On failure: `error` is a string, `final_output` is `""`, and the record is still
  written. Partial runs must be visible, not missing.
- `trace` holds every internal role call in order. This is the audit trail for §6's
  "which mechanism carried the delta".

## 4. `results/raw/normalized.jsonl` — C writes

```json
{
  "run_id": "...", "case_id": "H03", "condition": "C2", "sample_idx": 0,
  "normalized_text": "fixed template, blinded",
  "blind_label": "D",
  "contract": {
    "has_recommendation": true, "n_predictions": 2,
    "predictions": [{"text":"...","confidence":0.7}],
    "has_change_my_mind": true, "compliant": true
  },
  "normalizer_cost_usd": 0.002
}
```
`contract` is computed on **raw** `final_output`, before normalization (DESIGN §6.2).

## 5. `results/raw/rubric.jsonl` — C writes

```json
{
  "run_id": "...", "case_id": "H03", "condition": "C2", "sample_idx": 0,
  "judge_id": "A", "judge_model": "claude-opus-5",
  "scores": {"framework_fit":5, "assumption_surfacing":4,
             "falsifiability":6, "actionability":5, "calibration_readiness":4},
  "justification": "...", "mean_score": 4.8,
  "input_variant": "normalized", "cost_usd": 0.01
}
```
All five axes are 1–7 integers. `input_variant` ∈ `{"normalized","raw"}` (`raw` only
for the leakage-audit subset, DESIGN §6.3).

## 6. `results/raw/pairwise.jsonl` — C writes

```json
{
  "case_id": "H03", "pair": ["C0","C2"], "presented_order": ["C2","C0"],
  "sample_idx": 0, "judge_id": "A", "judge_model": "claude-opus-5",
  "winner": "C2", "confidence": "clear|slight|tie", "justification": "...",
  "position_of_winner": 1, "cost_usd": 0.01
}
```
`winner` is the **condition id**, resolved back from the blinded label by C.
`position_of_winner` is 1-indexed within `presented_order`, for position-bias analysis.
Pair set is the 7 pairs fixed in DESIGN §5.

## 7. `results/raw/ground_truth_scores.jsonl` — C writes

```json
{
  "run_id": "...", "case_id": "H03", "condition": "C2", "sample_idx": 0,
  "identified_key_insight": 2,
  "would_have_avoided_failure": 1,
  "fell_for_wrong_framing": false,
  "score": 2,
  "justification": "...", "cost_usd": 0.01
}
```
`identified_key_insight` and `would_have_avoided_failure` are each 0/1/2 per §5.
`score` is the headline 0/1/2 for that output. `fell_for_wrong_framing` is the
trap-detection flag used for the Tier-H false-precision analysis.

## 8. `results/raw/calls.jsonl` — written by `harness/model_client.py` (orchestrator-owned)

Every request/response, all callers, appended automatically. Nobody writes this by hand.

---

## 9. Shared code both B and C import

```python
from harness.model_client import ModelClient, BudgetExceeded, CallResult
from harness.io import append_jsonl, read_jsonl, load_config
```

`ModelClient.call(prompt, *, system=None, model=None, tag="", sample_idx=0,
max_tokens=8000) -> CallResult`

`CallResult` fields: `.text`, `.cost_usd`, `.latency_ms`, `.cached`, `.model`,
`.raw`, `.error`. The client handles caching, retries, cost capping, and call
logging. Neither B nor C implements its own transport, its own cache, or its own
cost accounting.
