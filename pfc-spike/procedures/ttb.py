"""Candidate 6: Take-the-Best as an inference-budget policy.

WHY THIS ONE IS THE INTERESTING TEST. Across five procedures the failure was always the
same: the model emits a stock value whenever it must produce a GRADED JUDGEMENT of
something the case does not state. Pre-mortem returned p=0.8 on 157 of 180 elicitations;
DQ scored `commitment` 0.0 on 36 of 36; RCF's tercile was MID on 17 of 18. Extraction, by
contrast, works - RCF's span verification ran at 94%.

Take-the-Best is the only procedure in the plan whose numbers come from DATA rather than
from the model:

  - the model only EXTRACTS binary facts, each with a verifiable span
  - the cue VALIDITIES are computed by leave-one-out over the labelled case base
  - the ordering, the stopping rule and the prediction are all arithmetic

So it is a direct test of the diagnosis. If TTB passes the gates where the other five
died, the boundary is confirmed: extraction yes, judgement no. If it dies the same way,
the whole procedure class is finished and that is a clean ending after five replications.

Target: whether a case is HARD for a competent baseline (median split on the plain-prompt
ground-truth score). A budget policy that predicts this routes deliberation where it pays
- which is exactly what our own capability x scaffold-harm result (r = -0.9) says matters.
"""
from __future__ import annotations

import json
from typing import Any

from procedures.executed import _ask_json, _span_ok

# Eight cues. Every one is a FACT the case either states or does not - never a grading.
# This is the design constraint the other five procedures violated.
CUES = [
    ("deadline_stated",
     "Does the case state a specific deadline, date, or window by which the decision must be made?"),
    ("numbers_conflict",
     "Does the case contain two estimates or forecasts that disagree with each other, or that come from parties who disagree?"),
    ("single_counterparty",
     "Does the outcome depend on one named counterparty, customer, supplier, or partner?"),
    ("recovery_stated",
     "Does the case state that the money or assets involved could be recovered, resold, or redeployed?"),
    ("precedent_stated",
     "Does the case state that this organisation has done something comparable before?"),
    ("multiple_objectives",
     "Does the case name two or more objectives that pull against each other?"),
    ("external_shock",
     "Does the case name a recent external event - a competitor move, a regulation, a market shift?"),
    ("quantified_downside",
     "Does the case give a specific number for what is lost if the course of action fails?"),
]

_CUE_SCHEMA = {
    "type": "object",
    "properties": {"present": {"type": "boolean"}, "evidence": {"type": "string"}},
    "required": ["present", "evidence"], "additionalProperties": False,
}


def extract_cues(case_text: str, client, model: str,
                 sample_idx: int = 0) -> tuple[dict, int] | None:
    vals, spans = {}, 0
    for key, q in CUES:
        a = _ask_json(client,
                      f"{case_text}\n\n---\n\n{q}\n\nAnswer true or false, and quote the "
                      f"sentence that shows it. If it is not in the case, answer false and "
                      f"leave the quote empty.",
                      model, f"ttb|cue|{key}", _CUE_SCHEMA, 900, sample_idx)
        if a is None:
            return None
        vals[key] = bool(a["present"])
        spans += int(_span_ok(a.get("evidence", ""), case_text))
    return vals, spans


def fit_validities(cue_table: dict[str, dict[str, bool]],
                   labels: dict[str, int], holdout: str | None = None) -> list[tuple]:
    """Cue validity = P(correct | this cue discriminates), estimated over all pairs of
    cases with opposite labels. Leave-one-out: the case being predicted is excluded, so
    a cue never earns validity from the case it is about to decide.

    Pure arithmetic over stored labels. No model call anywhere in this function.
    """
    ids = [c for c in cue_table if c != holdout and c in labels]
    out = []
    for key, _ in CUES:
        correct = disc = 0
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if labels[a] == labels[b]:
                    continue
                va, vb = cue_table[a][key], cue_table[b][key]
                if va == vb:
                    continue
                disc += 1
                # cue points to the case where it is present being the HARD one (label 1)
                hard = a if va else b
                correct += int(labels[hard] == 1)
        v = correct / disc if disc else 0.5
        # a cue that reliably points the WRONG way is just as informative, inverted
        out.append((key, max(v, 1 - v), v < 0.5, disc, correct))
    out.sort(key=lambda r: (-r[1], -r[3]))
    return out


def run_ttb(case_text: str, client, model: str, sample_idx: int = 0,
            _ctx: dict | None = None) -> dict[str, Any]:
    """One TTB decision. Requires a fitted context (cue table + labels) supplied by the
    runner; without it the procedure cannot execute, which is itself the honest answer:
    TTB is not a zero-shot procedure, it needs a case base."""
    ctx = _ctx or _load_ctx()
    if ctx is None:
        return {"executed": False, "reason": "no fitted cue table available",
                "artifact": {}}

    got = extract_cues(case_text, client, model, sample_idx)
    if got is None:
        return {"executed": False, "reason": "cue extraction failed", "artifact": {}}
    cues, spans = got

    # ---- CODE computes: order by validity, walk down, stop at the first cue that
    # discriminates for THIS case, predict from it. No model call below this line. ----
    order = ctx["validities"]
    stop_index, deciding, prediction = None, None, None
    for idx, (key, val, inverted, disc, _c) in enumerate(order):
        if cues[key]:                       # present -> this cue fires
            stop_index, deciding = idx, key
            prediction = 0 if inverted else 1
            break
    if stop_index is None:
        prediction, deciding, stop_index = ctx["base_rate_label"], "GUESS", len(order)

    return {
        "executed": True,
        "artifact": {
            "cues": cues, "spans_verified": spans, "spans_total": len(CUES),
            "cue_order": [k for k, *_ in order],
            "validity_table": [{"cue": k, "validity": round(v, 3), "inverted": inv,
                                "discriminations": d} for k, v, inv, d, _ in order],
            "stop_index": stop_index, "deciding_cue": deciding,
            "prediction_hard": bool(prediction),
            "n_cues_consulted": stop_index + 1,
            "frugality": round((stop_index + 1) / len(CUES), 3),
        },
        "narration_fact": (
            f"A take-the-best rule was applied. Cue validities were estimated from "
            f"{ctx['n_train']} comparable past cases. Walking the cues in validity order, "
            f"the first to discriminate was '{deciding}' at position {stop_index + 1} of "
            f"{len(CUES)}; it predicts this decision is "
            f"{'HARD - worth deliberating over' if prediction else 'STRAIGHTFORWARD'}. "
            f"{stop_index + 1} of {len(CUES)} cues were consulted."),
    }


_CTX_PATH = None


def _load_ctx() -> dict | None:
    from harness.io import resolve
    p = resolve("results", "ttb", "context.json")
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    d["validities"] = [tuple(r) for r in d["validities"]]
    return d


TTB_PROCEDURE = {
    "TTB": {"runner": run_ttb, "label": "Take-the-Best (inference-budget policy)",
            "named_instruction": "Apply the take-the-best heuristic to this decision."},
}
