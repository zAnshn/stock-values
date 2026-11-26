"""C3 — C2 plus adversarial critique. Three roles, not a swarm.

Mechanism added over C2: after the framework is committed and filled, a critic with a
*different objective* attacks that specific framework, and a synthesizer must then
defend, repair or switch, and write the final answer.

Context separation is structural, not requested. Each role is a separate
`client.call()`, and the transport holds no conversation state between calls, so there
is no shared context to leak. The critic receives exactly three things: the case, the
filled framework artifact, and its own role instructions. It never receives the
candidate list, the fit scores, the margin, or any of the constructor's deliberation --
so it cannot be anchored by how the framework won, only by what the framework says.

The three roles are: constructor (neutral system prompt, as in C0-C2), critic, and
synthesizer. Max 3 roles, as specified.

Calls: 5 when the first candidate round separates, 7 when it does not.
"""
from __future__ import annotations

from typing import Any

from harness.model_client import ModelClient

from conditions._common import (
    Pipeline,
    StepFailed,
    empty_meta,
    load_prompt,
    parse_critique_outcome,
    prompt,
)
from conditions._mechanisms import accumulate_evidence, commit_note_for, fill_and_derive

CONDITION = "C3"
MECHANISM = "C2 + adversarial critique (critic + synthesizer, separate contexts)"
EXPECTED_CALLS = (5, 7)


def run(case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
        sample_idx: int) -> dict[str, Any]:
    p = Pipeline(case, client, cfg, sample_idx, CONDITION)
    meta = empty_meta()

    try:
        framework = accumulate_evidence(p, meta)

        # The artifact is a draft, not a final answer: the contract belongs to the
        # synthesizer's output, which is the one that gets judged.
        draft = fill_and_derive(p, framework, commit_note_for(meta), final=False)

        critique = p.call(
            "critic",
            prompt("c3_critic", case_text=p.case_text, artifact=draft.text),
            system=load_prompt("role_critic"), max_tokens=p.intermediate_tokens)

        final = p.call(
            "synthesize",
            prompt("c3_synthesize", case_text=p.case_text, artifact=draft.text,
                   critique=critique.text, c4_addendum="")
            + p.contract(),
            system=load_prompt("role_synthesizer"), max_tokens=p.final_tokens)
    except StepFailed as exc:
        return p.finish("", meta, error=str(exc))

    # Read the synthesizer's own declared outcome out of its own answer. Nothing is
    # rewritten; if the marker is absent, meta says null rather than guessing.
    meta["critique_outcome"] = parse_critique_outcome(final.text)
    if meta["critique_outcome"] is None:
        p.note_degraded("synthesize:no_outcome_marker")

    return p.finish(final.text, meta)
