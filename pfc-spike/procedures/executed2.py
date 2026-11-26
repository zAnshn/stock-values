"""Candidates 3-5: pre-mortem, prospect-theory asymmetry detector, decision quality.

Ordered by AMPLIFICATION RISK, which G3 taught us is the thing that matters. Injecting a
randomised but authoritative-looking verdict halved decision quality (A2r 0.500 vs
baseline 0.944) - the model defers to anything that looks externally computed. So a
procedure that emits a VERDICT is a lever with no safety catch, while one that emits a
FLAG or an extra CONSIDERATION cannot do the same damage when its inputs are wrong.

  PT detector   emits a flag           lowest risk
  Pre-mortem    emits considerations   low risk
  DQ-6          emits a diagnosis      low risk (names the weakest link, does not decide)

Same design rules as procedures/executed.py: constrained decoding, one bounded step per
call, code does the arithmetic, span verification, proof-of-execution artifact, and a
named degenerate failure mode with a detector.
"""
from __future__ import annotations

import math
from typing import Any

from procedures.executed import _ask_json, _enum_schema, _span_ok

# --------------------------------------------------------------- 3. Pre-mortem

_CAUSE_SCHEMA = {
    "type": "object",
    "properties": {
        "cause": {"type": "string"},
        "observable": {"type": "string"},
        "probability_pct": {"type": "integer"},
        "evidence": {"type": "string"},
    },
    "required": ["cause", "observable", "probability_pct", "evidence"],
    "additionalProperties": False,
}

_LENSES = [
    "a false assumption in the plan turning out wrong",
    "a counterparty or supplier not doing what was expected",
    "the timeline slipping past the point where it still helps",
    "the money running out or the cost being larger than budgeted",
    "a competitor or market move that the plan did not anticipate",
]


def run_premortem(case_text: str, client, model: str,
                  sample_idx: int = 0) -> dict[str, Any]:
    """Assume the decision has failed twelve months from now; derive causes.

    Degenerate mode: generic causes ("execution risk", p=50) saturate the noisy-OR so
    the gate fires on every case - a constant-output classifier, exactly the C4 failure.
    Detector: specificity (does the cause name something from THIS case?) plus the gate
    rate, which must be strictly between 0% and 100%.
    """
    causes = []
    for i, lens in enumerate(_LENSES):
        c = _ask_json(client,
                      f"{case_text}\n\n---\n\nIt is twelve months from now and the main "
                      f"course of action in this case has clearly failed. One reason was "
                      f"{lens}.\n\nName that specific reason, an observable that would show "
                      f"it happening early, your probability that it occurs (0-100), and "
                      f"quote the sentence from the case that makes it plausible.",
                      model, f"pm|cause{i}", _CAUSE_SCHEMA, 900, sample_idx)
        if c is None:
            return {"executed": False, "reason": f"cause {i} failed", "artifact": {}}
        causes.append(c)

    # ---- CODE computes. ----
    # G2 REPAIR (one cycle). Noisy-OR was the wrong aggregate, not a mistuned one:
    # over five causes it cannot fall below 0.5 for any plausible probabilities
    # (1 - 0.7^5 = 0.83), so the gate fired on 100% of cases and stayed firing even
    # after every risk in the case was explicitly closed out (E4 0/10). And it is
    # arguably CORRECT that "at least one of five things goes wrong" is near-certain
    # for any real project - which is exactly why it carries no decision information.
    # What a pre-mortem is actually used for is whether any SINGLE failure mode is
    # likely enough to change the plan. So: max, not noisy-OR.
    ps = [min(max(c["probability_pct"], 0), 100) / 100.0 for c in causes]
    p_any = max(ps)
    spans = sum(_span_ok(c.get("evidence", ""), case_text) for c in causes)
    # specificity: does the cause text reuse concrete tokens from the case?
    ct_tokens = {w.strip(".,;:()").lower() for w in case_text.split() if len(w) > 5}
    spec = [len({w.strip(".,;:()").lower() for w in c["cause"].split() if len(w) > 5}
                & ct_tokens) for c in causes]
    gate = p_any > 0.5

    return {
        "executed": True,
        "artifact": {
            "n_causes": len(causes), "probabilities": ps,
            "p_max_single_cause": round(p_any, 4), "gate_fires": gate,
            "p_noisy_or_deprecated": round(1.0 - math.prod(1.0 - p for p in ps), 4),
            "spans_verified": spans, "spans_total": len(causes),
            "specificity_per_cause": spec,
            "mean_specificity": round(sum(spec) / len(spec), 2),
            "causes": [c["cause"][:90] for c in causes],
            "observables": [c["observable"][:90] for c in causes],
        },
        "narration_fact": (
            "A pre-mortem was run: assuming failure twelve months out, "
            f"{len(causes)} distinct failure modes were derived with individually "
            f"elicited probabilities. The single most likely failure mode carries a "
            f"computed probability of {p_any:.0%}. The two most likely: "
            + "; ".join(c["cause"][:80] for c in
                        sorted(causes, key=lambda x: -x["probability_pct"])[:2]) + "."),
    }


# ------------------------------------ 4. Prospect-theory asymmetry detector

_ALPHA, _LAMBDA, _GAMMA = 0.88, 2.25, 0.61   # Tversky & Kahneman 1992


def _v(x: float) -> float:
    return x ** _ALPHA if x >= 0 else -_LAMBDA * ((-x) ** _ALPHA)


def _w(p: float) -> float:
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return (p ** _GAMMA) / (((p ** _GAMMA) + ((1 - p) ** _GAMMA)) ** (1 / _GAMMA))


_OUTCOME_SCHEMA = {
    "type": "object",
    "properties": {
        "good_case_gain_pct": {"type": "integer"},
        "good_case_probability_pct": {"type": "integer"},
        "bad_case_loss_pct": {"type": "integer"},
        "bad_case_probability_pct": {"type": "integer"},
    },
    "required": ["good_case_gain_pct", "good_case_probability_pct",
                 "bad_case_loss_pct", "bad_case_probability_pct"],
    "additionalProperties": False,
}


def run_pt_detector(case_text: str, client, model: str,
                    sample_idx: int = 0) -> dict[str, Any]:
    """Detect payoff asymmetry: does loss-averse weighting flip the ranking?

    Emits a FLAG, not a verdict - deliberately the lowest-amplification design in the
    set. A wrong flag costs a wasted second look; a wrong verdict cost 0.44 points in G3.

    Degenerate mode: no outcome ever coded as a loss, so lambda is inert and the flag
    never fires. Detector: the share of cases with a non-zero bad_case_loss_pct, and the
    flag base rate, which must be strictly between 0% and 100%.
    """
    o = _ask_json(client,
                  f"{case_text}\n\n---\n\nConsider the main course of action against the "
                  f"status quo, measured as a percentage of the amount at stake.\n\n"
                  f"Give the gain if it goes well and its probability, and the loss if it "
                  f"goes badly and its probability. Losses are positive numbers.",
                  model, "pt|outcomes", _OUTCOME_SCHEMA, 900, sample_idx)
    if o is None:
        return {"executed": False, "reason": "outcome elicitation failed", "artifact": {}}

    # ---- CODE computes. ----
    g, pg = o["good_case_gain_pct"] / 100.0, min(max(o["good_case_probability_pct"], 0), 100) / 100.0
    b, pb = -abs(o["bad_case_loss_pct"]) / 100.0, min(max(o["bad_case_probability_pct"], 0), 100) / 100.0
    ev = pg * g + pb * b
    pt = _w(pg) * _v(g) + _w(pb) * _v(b)
    ev_says = "ACT" if ev > 0 else "HOLD"
    pt_says = "ACT" if pt > 0 else "HOLD"
    flag = ev_says != pt_says

    return {
        "executed": True,
        "artifact": {
            "gain": g, "p_gain": pg, "loss": b, "p_loss": pb,
            "expected_value": round(ev, 4), "prospect_value": round(pt, 4),
            "ev_verdict": ev_says, "pt_verdict": pt_says,
            "asymmetry_flag": flag, "loss_coded": b < 0,
            "params": {"alpha": _ALPHA, "lambda": _LAMBDA, "gamma": _GAMMA},
        },
        "narration_fact": (
            f"Payoff profile: {g:+.0%} at {pg:.0%} probability against {b:+.0%} at "
            f"{pb:.0%}. Plain expected value is {ev:+.3f} ({ev_says}). Re-weighted for "
            f"loss aversion (Tversky-Kahneman, lambda=2.25) it is {pt:+.3f} ({pt_says}). "
            + ("The two disagree: this decision is sensitive to how losses are weighted, "
               "so the payoff asymmetry is doing the work, not the expected value."
               if flag else
               "Both agree, so the recommendation is not an artefact of loss weighting.")),
    }


# ---------------------------------------------- 5. Decision Quality, six elements

_DQ = [
    ("frame", ["The case states what is in and out of scope for this decision.",
               "The case states whose decision this is and on what timescale."]),
    ("alternatives", ["More than one genuinely different course of action is available.",
                      "At least one alternative is not a variant of another."]),
    ("information", ["The key quantity this turns on is measured rather than assumed.",
                     "The case names the source of its most important number."]),
    ("values", ["The case states which objective wins if two conflict.",
                "The case names a cost the decision-maker is willing to bear."]),
    ("reasoning", ["A causal chain from action to outcome is stated, not just asserted.",
                   "The main risk is quantified rather than named."]),
    ("commitment", ["The organisation can actually execute the action described.",
                    "Someone is identified who would own the follow-through."]),
]

# G2 REPAIR (one cycle). Boolean checks made the weakest-link score collapse: with two
# binary checks per element, min() over six elements was 0.0 on 100% of cases, and the
# argmin was decided by whichever element happened to tie first (frame, 81%). Decision
# quality is scored on a continuum in practice, not as a pass/fail. A three-level grade
# keeps the weakest-link logic intact while giving min() something to discriminate on.
_CHECK_SCHEMA = {
    "type": "object",
    "properties": {"holds": {"type": "string",
                             "enum": ["FULLY", "PARTLY", "NOT_AT_ALL"]},
                   "evidence": {"type": "string"}},
    "required": ["holds", "evidence"], "additionalProperties": False,
}
_GRADE = {"FULLY": 1.0, "PARTLY": 0.5, "NOT_AT_ALL": 0.0}


def run_dq6(case_text: str, client, model: str, sample_idx: int = 0) -> dict[str, Any]:
    """Six decision-quality elements, weakest-link scored.

    Emits a DIAGNOSIS (which element is weakest), not a verdict.

    Degenerate mode: a flat profile - every element scores the same, so argmin is
    arbitrary and the diagnosis is noise. Detector: at least three DISTINCT binding
    elements must appear across the case set.
    """
    scores, spans, detail = {}, 0, {}
    for elem, checks in _DQ:
        hits = []
        for j, check in enumerate(checks):
            a = _ask_json(client,
                          f"{case_text}\n\n---\n\nDoes this statement hold for the case?\n\n"
                          f"\"{check}\"\n\nAnswer true or false and quote the sentence that "
                          f"decides it. If nothing in the case supports it, answer false.",
                          model, f"dq|{elem}|{j}", _CHECK_SCHEMA, 900, sample_idx)
            if a is None:
                return {"executed": False, "reason": f"check {elem}/{j} failed",
                        "artifact": {}}
            hits.append(_GRADE[a["holds"]])
            spans += int(_span_ok(a.get("evidence", ""), case_text))
        scores[elem] = sum(hits) / len(hits)
        detail[elem] = hits

    # ---- CODE computes: the chain is only as good as its weakest link. ----
    weakest = min(scores, key=lambda k: scores[k])
    dq = scores[weakest]

    return {
        "executed": True,
        "artifact": {
            "scores": scores, "checks": detail, "dq_score": dq,
            "binding_element": weakest, "spans_verified": spans,
            "spans_total": sum(len(c) for _, c in _DQ),
            "n_distinct_scores": len(set(scores.values())),
        },
        "narration_fact": (
            "A decision-quality audit scored six elements (frame, alternatives, "
            "information, values, reasoning, commitment). A decision is only as good as "
            f"its weakest element, and here that is **{weakest}** at "
            f"{dq:.0%}. Full profile: "
            + ", ".join(f"{k} {v:.0%}" for k, v in scores.items()) + "."),
    }


EXTRA_PROCEDURES = {
    "PM": {"runner": run_premortem, "label": "Pre-mortem",
           "named_instruction": "Apply a pre-mortem to this decision."},
    "PT": {"runner": run_pt_detector, "label": "Prospect-theory asymmetry detector",
           "named_instruction": "Check this decision for payoff asymmetry using prospect theory."},
    "DQ": {"runner": run_dq6, "label": "Decision Quality (six elements)",
           "named_instruction": "Apply the six-element decision-quality framework to this decision."},
}
