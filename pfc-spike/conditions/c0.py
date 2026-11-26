"""C0 — Baseline. One call, no scaffold. This is the bar every other rung must beat.

Deliberately weak by construction, and it must stay that way:
  * no protocol, no role play, no "think step by step", no decomposition
  * the same neutral system prompt every other constructor call uses, so the C0->C1
    delta is the scaffold and not the system prompt
  * the output contract is *requested* here and nowhere enforced

If C0 ignores the contract, that non-compliance is the finding. Nothing in this file
repairs, retries or post-processes the answer -- `final_output` is verbatim model text
(SCHEMAS.md §3).
"""
from __future__ import annotations

from typing import Any

from harness.model_client import ModelClient

from conditions._common import (Pipeline, StepFailed, constructor_system,
                                empty_meta, prompt)

CONDITION = "C0"
MECHANISM = "none (baseline)"
EXPECTED_CALLS = (1, 1)


def run(case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
        sample_idx: int) -> dict[str, Any]:
    p = Pipeline(case, client, cfg, sample_idx, CONDITION)
    meta = empty_meta()  # C0 has all-null meta by construction

    system = constructor_system(CONDITION)
    body = prompt("c0_baseline", case_text=p.case_text)
    ask = body + p.contract()

    try:
        res = p.call("baseline", ask, system=system,
                     max_tokens=p.final_tokens)
    except StepFailed as exc:
        return p.finish("", meta, error=str(exc))

    return p.finish(res.text, meta)
