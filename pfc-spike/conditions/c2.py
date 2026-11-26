"""C2 — C1 plus evidence accumulation (drift-diffusion analog).

Mechanism added over C1: instead of constructing one framework and using it, C2
generates >= `min_candidates` genuinely different candidate frameworks, scores each
against the case on explicit fit criteria in a separate call, and commits only when the
leader beats the runner-up by `commit_margin`. Failing that it runs one more candidate
round; at `max_rounds` the commit is forced and `meta.forced_commit` records it.

Everything below the new rung is held constant with C1: same neutral system prompt,
same fill-then-derive step, same appended output contract on the final answer.

Calls: 3 when the first round separates, 5 when it does not.
"""
from __future__ import annotations

from typing import Any

from harness.model_client import ModelClient

from conditions._common import Pipeline, StepFailed, empty_meta
from conditions._mechanisms import accumulate_evidence, commit_note_for, fill_and_derive

CONDITION = "C2"
MECHANISM = "C1 + evidence accumulation over >=3 candidate frameworks, margin commit"
EXPECTED_CALLS = (3, 5)


def run(case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
        sample_idx: int) -> dict[str, Any]:
    p = Pipeline(case, client, cfg, sample_idx, CONDITION)
    meta = empty_meta()

    try:
        framework = accumulate_evidence(p, meta)
        res = fill_and_derive(p, framework, commit_note_for(meta), final=True)
    except StepFailed as exc:
        # meta is written even on failure: which round it died in is the diagnostic.
        return p.finish("", meta, error=str(exc))

    return p.finish(res.text, meta)
