"""C1 — Explicit framework construction. One call, forced four-step protocol.

Mechanism added over C0: the model must classify the decision, then SELECT OR CONSTRUCT
a decision model with named axes / stated granularity / explicit exclusions, then fill
that model with case facts, then derive the verdict from the filled model. The filled
model has to appear in the output, not be referred to.

Held constant with C0 on purpose: same neutral system prompt, same single call, same
appended output contract. The only difference between C0 and C1 is the protocol text in
`prompts/c1_construct.md`, which is exactly what the ablation is meant to isolate.
"""
from __future__ import annotations

from typing import Any

from harness.model_client import ModelClient

from conditions._common import (Pipeline, StepFailed, constructor_system,
                                empty_meta, prompt)

CONDITION = "C1"
MECHANISM = "explicit framework construction (classify / construct / fill / derive)"
EXPECTED_CALLS = (1, 1)


def run(case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
        sample_idx: int) -> dict[str, Any]:
    p = Pipeline(case, client, cfg, sample_idx, CONDITION)
    meta = empty_meta()

    system = constructor_system(CONDITION)
    body = prompt("c1_construct", case_text=p.case_text)
    ask = body + p.contract()

    try:
        res = p.call("construct", ask, system=system,
                     max_tokens=p.final_tokens)
    except StepFailed as exc:
        return p.finish("", meta, error=str(exc))

    # C1 builds exactly one framework, so there is no candidate set, no margin and no
    # round structure. Those meta fields stay null rather than being faked as 1.
    return p.finish(res.text, meta)
