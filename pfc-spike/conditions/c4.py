"""C4 — C3 plus uncertainty modulation (ACh / NE analog).

Mechanism added over C3: the dominant uncertainty is classified twice -- once before
any framework is chosen, once after the framework is chosen -- and the second
classification carries a mandatory consequence.

  expected   -> known unknowns *inside* the frame. Proceed, widen the intervals.
  unexpected -> the surprise indicts the *frame*. A framework revision loop is
                mandatory (`conditions_cfg.c4.revision_required_on_unexpected`);
                within-frame optimisation is explicitly forbidden at that step.

Both classifications and their consequence are required to appear in the final output,
which is why the synthesizer prompt carries the uncertainty-accounting addendum.

Role count is unchanged from C3 at three: the two classification calls and the revision
call are made by the constructor role under the same neutral system prompt used in
C0-C3. Classification is a step, not a fourth persona.

Calls: 7 minimum; +1 when the frame is revised, +2 when the candidate round repeats.
"""
from __future__ import annotations

from typing import Any

from harness.model_client import ModelClient, extract_json

from conditions._common import (
    Pipeline,
    StepFailed,
    coerce_candidates,
    constructor_system,
    empty_meta,
    format_framework,
    load_prompt,
    parse_critique_outcome,
    parse_uncertainty,
    prompt,
)
from conditions._mechanisms import accumulate_evidence, commit_note_for, fill_and_derive

CONDITION = "C4"
MECHANISM = "C3 + uncertainty modulation (pre/post classification, mandatory revision)"
EXPECTED_CALLS = (7, 10)


def _reason(blob: dict[str, Any] | None, fallback: str) -> str:
    if not isinstance(blob, dict):
        return fallback
    for key in ("dominant_uncertainty", "evidence", "consequence"):
        v = blob.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return fallback


def _revised_framework(blob: dict[str, Any] | None,
                       old: dict[str, Any]) -> dict[str, Any] | None:
    """Read a revised framework out of the revision response, tolerantly.

    Returns None if nothing framework-shaped came back, so the caller can record a
    degraded revision rather than silently continuing with the old frame as if the
    mandatory loop had run.
    """
    if not isinstance(blob, dict):
        return None
    name = blob.get("name") or blob.get("framework") or blob.get("winner")
    axes = blob.get("axes") or blob.get("dimensions")
    if name and axes:
        if isinstance(axes, str):
            axes = [a.strip() for a in axes.split(",") if a.strip()]
        return {
            "name": str(name).strip(),
            "axes": [str(a).strip() for a in axes],
            "granularity": blob.get("granularity"),
            "excludes": blob.get("excludes") or blob.get("exclusions") or [],
            "binding_constraint": blob.get("binding_constraint"),
            "hides": blob.get("hides"),
            "what_the_old_frame_missed": blob.get("what_the_old_frame_missed"),
        }
    # Some models answer a "give me one object" prompt with a one-item list.
    cands = coerce_candidates(blob)
    if cands:
        c = dict(cands[0])
        c["what_the_old_frame_missed"] = blob.get("what_the_old_frame_missed")
        return c
    return None


def run(case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
        sample_idx: int) -> dict[str, Any]:
    p = Pipeline(case, client, cfg, sample_idx, CONDITION)
    meta = empty_meta()
    meta["framework_revised"] = False
    revision_required = bool(
        ((cfg.get("conditions_cfg") or {}).get("c4") or {})
        .get("revision_required_on_unexpected", True))
    neutral = constructor_system(CONDITION)

    try:
        # --- classification 1: before any framework exists --------------------
        pre = p.call("classify_pre",
                     prompt("c4_classify_pre", case_text=p.case_text),
                     system=neutral, max_tokens=p.intermediate_tokens)
        pre_blob = extract_json(pre.text)
        pre_class = parse_uncertainty(pre_blob)
        if pre_class is None:
            p.note_degraded("classify_pre:unparsed")
        pre_reason = _reason(pre_blob, "not stated by the classifier")
        meta["uncertainty_class_pre"] = pre_class

        # --- C2 mechanism, unchanged ------------------------------------------
        framework = accumulate_evidence(p, meta)

        # --- classification 2: after the frame is committed --------------------
        post = p.call(
            "classify_post",
            prompt("c4_classify_post", case_text=p.case_text,
                   framework_block=format_framework(framework),
                   pre_class=pre_class or "unclassified", pre_reason=pre_reason),
            system=neutral, max_tokens=p.intermediate_tokens)
        post_blob = extract_json(post.text)
        post_class = parse_uncertainty(post_blob)
        if post_class is None:
            p.note_degraded("classify_post:unparsed")
        post_reason = _reason(post_blob, "not stated by the classifier")
        meta["uncertainty_class_post"] = post_class
        # The schema's single field carries the classification that drove behaviour.
        meta["uncertainty_class"] = post_class

        # --- mandatory revision loop on `unexpected` --------------------------
        commit_note = commit_note_for(meta)
        if post_class == "unexpected" and revision_required:
            rev = p.call(
                "revise_framework",
                prompt("c4_revise", case_text=p.case_text,
                       framework_block=format_framework(framework),
                       post_reason=post_reason),
                system=neutral, max_tokens=p.intermediate_tokens)
            revised = _revised_framework(extract_json(rev.text), framework)
            if revised is None:
                p.note_degraded("revise_framework:unparsed")
            else:
                framework = revised
                meta["framework_revised"] = True
                meta["chosen_framework_name"] = framework["name"]
                commit_note = prompt(
                    "commit_note_revised",
                    n_candidates=meta.get("n_candidate_frameworks"),
                    what_was_missed=(framework.get("what_the_old_frame_missed")
                                     or post_reason))

        # --- C3 mechanism, unchanged ------------------------------------------
        draft = fill_and_derive(p, framework, commit_note, final=False)

        critique = p.call(
            "critic",
            prompt("c3_critic", case_text=p.case_text, artifact=draft.text),
            system=load_prompt("role_critic"), max_tokens=p.intermediate_tokens)

        addendum = prompt("c4_synthesize_addendum",
                          pre_class=pre_class or "unclassified", pre_reason=pre_reason,
                          post_class=post_class or "unclassified",
                          post_reason=post_reason)
        final = p.call(
            "synthesize",
            prompt("c3_synthesize", case_text=p.case_text, artifact=draft.text,
                   critique=critique.text, c4_addendum=addendum)
            + p.contract(),
            system=load_prompt("role_synthesizer"), max_tokens=p.final_tokens)
    except StepFailed as exc:
        return p.finish("", meta, error=str(exc))

    meta["critique_outcome"] = parse_critique_outcome(final.text)
    if meta["critique_outcome"] is None:
        p.note_degraded("synthesize:no_outcome_marker")

    return p.finish(final.text, meta)
