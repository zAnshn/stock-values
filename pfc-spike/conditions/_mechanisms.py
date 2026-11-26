"""The two mechanism steps that more than one rung of the ladder uses.

Shared on purpose. C3 is defined as "C2 plus adversarial critique" and C4 as "C3 plus
uncertainty modulation"; if each rung owned a private copy of the evidence-accumulation
loop those copies would drift, and the ablation would silently stop being an ablation.
Keeping the shared mechanism in one place makes "identical below the new rung" a
structural fact rather than a claim.

Nothing here is a new mechanism. Every rung that calls these functions calls them the
same way, with the same prompts, under the same neutral system prompt.
"""
from __future__ import annotations

from typing import Any

from harness.model_client import extract_json

from conditions._common import (
    Pipeline,
    StepFailed,
    attach_scores,
    constructor_system,
    coerce_candidates,
    coerce_scores,
    distinctness,
    format_candidates,
    format_framework,
    load_prompt,
    prompt,
    render,
)


def _c2cfg(cfg: dict[str, Any]) -> tuple[int, float, int]:
    c = (cfg.get("conditions_cfg") or {}).get("c2") or {}
    return (int(c.get("min_candidates", 3)),
            float(c.get("commit_margin", 1.0)),
            int(c.get("max_rounds", 2)))


def accumulate_evidence(p: Pipeline, meta: dict[str, Any]) -> dict[str, Any]:
    """Drift-diffusion analog: generate candidates, score them, commit on a margin.

    Commits only when the leader beats the runner-up by `commit_margin`. Otherwise it
    runs one more candidate round; at `max_rounds` the commit is forced and logged.
    Writes n_candidate_frameworks / chosen_framework_name / margin_over_runner_up /
    n_rounds / forced_commit / candidates_distinct into `meta`. Returns the winner.
    """
    min_candidates, commit_margin, max_rounds = _c2cfg(p.cfg)
    system = constructor_system(p.condition)
    addendum_tpl = load_prompt("c2_candidates_round2_addendum")

    candidates: list[dict[str, Any]] = []
    round_no = 0
    forced = False
    margin: float | None = None
    winner: dict[str, Any] | None = None

    while True:
        round_no += 1

        # --- 1. generate genuinely different candidates -----------------------
        if round_no == 1:
            prior_block = ""
        else:
            prior_block = render(
                addendum_tpl,
                prior_candidates=format_candidates(candidates, with_scores=True))
        gen = p.call(
            f"candidates_r{round_no}",
            prompt("c2_candidates", case_text=p.case_text,
                   min_candidates=min_candidates, prior_block=prior_block),
            system=system, max_tokens=p.intermediate_tokens)
        fresh = coerce_candidates(extract_json(gen.text))
        if not fresh:
            raise StepFailed(f"candidates_r{round_no}",
                             "no parsable candidate list in response")
        candidates.extend(fresh)

        # --- 2. score every candidate on explicit fit criteria ----------------
        sc = p.call(
            f"score_r{round_no}",
            prompt("c2_score", case_text=p.case_text,
                   candidates_block=format_candidates(candidates)),
            system=system, max_tokens=p.intermediate_tokens)
        scores = coerce_scores(extract_json(sc.text))
        if not scores:
            raise StepFailed(f"score_r{round_no}",
                             "no parsable fit scores in response")
        meta["score_match_mode"] = attach_scores(candidates, scores)
        if meta["score_match_mode"] != "by_name":
            p.note_degraded(f"score_r{round_no}:{meta['score_match_mode']}")

        ranked = sorted((c for c in candidates if c.get("fit_score") is not None),
                        key=lambda c: c["fit_score"], reverse=True)
        if not ranked:
            raise StepFailed(f"score_r{round_no}",
                             "scores did not match any candidate")
        winner = ranked[0]

        # --- 3. commit only on a margin --------------------------------------
        if len(ranked) < 2:
            # Nothing to beat: the commit cannot have been earned by evidence.
            margin = None
            forced = True
            p.note_degraded(f"score_r{round_no}:single_scored_candidate")
            break
        margin = float(ranked[0]["fit_score"] - ranked[1]["fit_score"])
        if margin > commit_margin:
            break
        if round_no >= max_rounds:
            forced = True
            break

    distinct, note = distinctness(candidates)
    meta["forced_commit"] = forced
    meta["n_candidate_frameworks"] = len(candidates)
    meta["chosen_framework_name"] = winner["name"] if winner else None
    meta["margin_over_runner_up"] = margin
    meta["n_rounds"] = round_no
    meta["candidates_distinct"] = distinct
    meta["candidate_names"] = [c["name"] for c in candidates]
    if not distinct:
        p.note_degraded(f"candidates_not_distinct: {note}")

    assert winner is not None  # loop cannot exit without one
    return winner


def commit_note_for(meta: dict[str, Any]) -> str:
    """Tell the filler how securely the frame was chosen. Provenance, not persuasion."""
    n = meta.get("n_candidate_frameworks")
    m = meta.get("margin_over_runner_up")
    margin_text = "an unmeasurable" if m is None else f"{m:.1f}"
    name = "commit_note_forced" if meta.get("forced_commit") else "commit_note_clear"
    return prompt(name, n_candidates=n, margin=margin_text)


def fill_and_derive(p: Pipeline, framework: dict[str, Any], commit_note: str, *,
                    final: bool, step: str = "fill_derive"):
    """Apply one committed framework to the case.

    `final=True`  -> the answer is the deliverable, so the output contract is appended.
    `final=False` -> the answer is an internal artifact for the critic and synthesizer,
                     so the draft note is appended instead and the contract is not,
                     because a draft that already carries predictions would let the
                     synthesizer pass the critique stage through untouched.
    """
    suffix = p.contract() if final else load_prompt("suffix_draft")
    return p.call(
        step,
        prompt("fill_derive", case_text=p.case_text,
               framework_block=format_framework(framework),
               commit_note=commit_note, suffix=suffix),
        system=constructor_system(p.condition),
        # The draft must carry a whole filled model, so it gets the final-answer
        # ceiling even though it is internal. Truncating it would hand the critic a
        # half-written artifact and make the critique measure truncation.
        max_tokens=p.final_tokens)
