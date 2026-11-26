"""Executed (A2) implementations of two decision procedures.

Design rules, each traceable to a measurement (the internal validation plan, not published §2):
  - grammar-constrained decoding on every micro-call (deletes the unconstrained-emission
    failure class: 45/90 parse failures measured on a 14B model without it)
  - one bounded step per model call; the loop lives here, not in the prompt
  - the model classifies / picks from closed menus; ALL arithmetic runs in this file
  - factual assertions carry a verbatim span that code checks against the case text
  - every run emits a proof-of-execution artifact verifiable end to end by code
  - degenerate-execution detectors are part of the procedure, not an afterthought
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

PROC = Path(__file__).resolve().parent

MICRO_SYS = ("You answer only with the requested JSON object. No prose, no markdown.")

# Micro-call token budgets are deliberately generous (700-900, not 40-200). Reasoning
# models spend the budget on reasoning tokens BEFORE emitting content: measured on
# qwen3.8-27b and qwen3.8-2.4t, max_tokens=40 returned an empty body with
# finish_reason=length, while 600 produced the answer in 71 tokens. A tight budget
# does not save money on these models, it silently produces nothing.


# --------------------------------------------------------------------------- utils

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def _span_ok(span: str, case_text: str) -> bool:
    """Span verification. Small models paraphrase, so require a substantial literal
    overlap rather than exact equality: the longest 6-word shingle must appear."""
    sp, ct = _norm(span), _norm(case_text)
    if not sp:
        return False
    if sp in ct:
        return True
    w = sp.split()
    return any(" ".join(w[i:i + 6]) in ct for i in range(max(len(w) - 5, 0)))


def _ask_json(client, prompt: str, model: str, tag: str, schema: dict,
              max_tokens: int = 200, sample_idx: int = 0) -> dict | None:
    # Reasoning off: a closed-set micro-call has nothing to reason about, and leaving
    # it on made two reasoning models emit empty bodies on 500+ calls (the tokens were
    # spent thinking before any content appeared). Models that refuse the flag are
    # handled by the client's 400-fallback.
    r = client.call(prompt, system=MICRO_SYS, model=model, tag=tag,
                    max_tokens=max_tokens, schema=schema, sample_idx=sample_idx,
                    reasoning={"enabled": False})
    if not r.ok:
        return None
    try:
        return json.loads(r.text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", r.text, re.S)
        try:
            return json.loads(m.group()) if m else None
        except json.JSONDecodeError:
            return None


def _enum_schema(field: str, options: list[str]) -> dict:
    return {"type": "object",
            "properties": {field: {"type": "string", "enum": options}},
            "required": [field], "additionalProperties": False}


_BOOL_SPAN_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "boolean"},
                   "evidence": {"type": "string"}},
    "required": ["answer", "evidence"], "additionalProperties": False,
}


# ----------------------------------------------------------------- RCF (procedure 1)

def _load_classes() -> list[dict]:
    return json.loads((PROC / "reference_classes.json").read_text(encoding="utf-8"))["classes"]


# G1 REPAIR. The previous version asked the model directly for LOW/MID/HIGH and got MID
# on 17 of 18 runs - a 94% modal share, failing gate E2 (<=80%). A three-point menu with
# no anchor pushes the model to the middle. Replaced by three bounded binary questions
# about observable case features; code counts them and interpolates the quantile. This
# also moves the judgement from "how good is this case" (vague) to "is this specific
# thing true" (checkable, and span-verifiable).
_ANCHORS = [
    ("constraint_relieved",
     "What does the main proposed course of action actually address?",
     "A", "It relieves the constraint that is currently binding in this case.",
     "B", "It addresses something real but not currently binding."),
    ("evidence_firsthand",
     "The single most important number or fact this decision turns on is:",
     "A", "Measured, audited, or already observed.",
     "B", "Forecast, assumed, or supplied by a party with an interest in the answer."),
    ("precedent_success",
     "Regarding comparable prior experience, the case states that:",
     "A", "This organisation has already completed something of comparable scope.",
     "B", "It has not, or the case does not say."),
]


def run_rcf(case_text: str, client, model: str, sample_idx: int = 0) -> dict[str, Any]:
    classes = _load_classes()
    by_id = {c["class_id"]: c for c in classes}
    menu = "\n".join(f"- {c['class_id']}: {c['label']}" for c in classes)

    got = _ask_json(client,
                    f"{case_text}\n\n---\n\nWhich ONE reference class best matches the "
                    f"decision in this case?\n\n{menu}",
                    model, "rcf|classify",
                    _enum_schema("class_id", [c["class_id"] for c in classes]), 700, sample_idx)
    if not got:
        return {"executed": False, "reason": "class assignment failed", "artifact": {}}
    row = by_id[got["class_id"]]

    # G2 REPAIR (one cycle). Boolean anchors drew acquiescence: evidence_firsthand came
    # back True on 100% of runs and constraint_relieved on 92%, both failing E2. A yes/no
    # question offers a "yes" to agree with; a forced choice between two named
    # alternatives does not. Same judgement, no agreeable option.
    anchors, spans_ok = {}, 0
    for key, stem, la, ta, lb, tb in _ANCHORS:
        a = _ask_json(client,
                      f"{case_text}\n\n---\n\n{stem}\n\n{la}) {ta}\n{lb}) {tb}\n\n"
                      f"Choose {la} or {lb}, and quote the sentence from the case that "
                      f"decides it.",
                      model, f"rcf|anchor|{key}",
                      {"type": "object",
                       "properties": {"choice": {"type": "string", "enum": [la, lb]},
                                      "evidence": {"type": "string"}},
                       "required": ["choice", "evidence"], "additionalProperties": False},
                      900, sample_idx)
        if a is None:
            return {"executed": False, "reason": f"anchor {key} failed",
                    "artifact": {"class_id": row["class_id"]}}
        anchors[key] = (a["choice"] == la)     # the A option is always the favourable one
        spans_ok += int(_span_ok(a.get("evidence", ""), case_text))

    # ---- CODE computes. No model call involved. ----
    favourable = sum(anchors.values())
    q10, q50, q90 = row["q10"], row["q50"], row["q90"]
    interp = q10 + (favourable / 3.0) * (q90 - q10)      # no artificial tercile bucket
    n = row["n"]
    w = n / (n + 50.0)                                    # weak classes pull to the median
    forecast = round(w * interp + (1 - w) * (0.5 * interp + 0.5 * q50), 4)

    return {
        "executed": True,
        "forecast": forecast,
        "artifact": {
            "class_id": row["class_id"], "row_n": n,
            "source_quality": row["source_quality"], "source": row["source"],
            "anchors": anchors, "favourable_count": favourable,
            "spans_verified": spans_ok, "spans_total": len(_ANCHORS),
            "q10": q10, "q50": q50, "q90": q90,
            "interpolated": round(interp, 4), "shrinkage_w": round(w, 4),
            "forecast": forecast,
        },
        "narration_fact": (
            f"Reference class: {row['label']} (n={n}, {row['source_quality']}). "
            f"{favourable} of 3 favourable case features present. "
            f"Base rate for a comparable case: {forecast:.0%} probability that the "
            f"committed course of action meets its objective."
        ),
    }


# --------------------------------------------------- Real options (procedure 2)

_SIGMA = {"LOW": 0.20, "MEDIUM": 0.40, "HIGH": 0.60}
_RHO = {"EASILY_REVERSIBLE": 0.9, "PARTLY_REVERSIBLE": 0.5, "IRREVERSIBLE": 0.05}


def _beta(r: float, delta: float, sigma: float) -> float:
    """Dixit-Pindyck positive root. Closed form; textbook."""
    a = (r - delta) / sigma ** 2
    return 0.5 - a + math.sqrt((a - 0.5) ** 2 + 2 * r / sigma ** 2)


def run_real_options(case_text: str, client, model: str,
                     sample_idx: int = 0) -> dict[str, Any]:
    sig = _ask_json(client,
                    f"{case_text}\n\n---\n\nHow uncertain is the payoff of the main course "
                    f"of action over the next two years? LOW means the outcome is largely "
                    f"foreseeable; HIGH means it could plausibly double or halve.",
                    model, "ro|sigma", _enum_schema("uncertainty", list(_SIGMA)), 700, sample_idx)
    # G2 REPAIR (one cycle). The abstract phrasing ("how recoverable is the spend")
    # produced IRREVERSIBLE ZERO times across 46 runs - even on cases where the text
    # explicitly stated nothing was recoverable. It failed E4 at 0/9. Naming the concrete
    # consequence of each option gives the model something in the case to match against.
    rev = _ask_json(client,
                    f"{case_text}\n\n---\n\nSuppose the main course of action is taken and "
                    f"proves wrong. What happens to the money and time already committed?\n\n"
                    f"EASILY_REVERSIBLE) Most of it can be recovered, resold, or redeployed "
                    f"elsewhere.\n"
                    f"PARTLY_REVERSIBLE) Roughly half is lost; the rest has some other use.\n"
                    f"IRREVERSIBLE) Almost all of it is lost - the assets are bespoke, the "
                    f"commitment is contractual, or the window has closed.",
                    model, "ro|rho",
                    _enum_schema("reversibility", list(_RHO)), 700, sample_idx)
    vi = _ask_json(client,
                   f"{case_text}\n\n---\n\nEstimate the ratio of expected value to required "
                   f"outlay for the main course of action. 1.0 means it exactly breaks even; "
                   f"2.0 means it returns twice the outlay.",
                   model, "ro|vi",
                   {"type": "object",
                    "properties": {"ratio": {"type": "number"}},
                    "required": ["ratio"], "additionalProperties": False}, 700, sample_idx)
    probe = _ask_json(client,
                      f"{case_text}\n\n---\n\nIs there a materially cheaper way to buy "
                      f"information first - a pilot, a study, a staged test - before "
                      f"committing fully?",
                      model, "ro|probe",
                      {"type": "object",
                       "properties": {"probe_available": {"type": "boolean"}},
                       "required": ["probe_available"], "additionalProperties": False}, 700, sample_idx)

    missing = [k for k, v in {"sigma": sig, "reversibility": rev,
                              "v_over_i": vi, "probe": probe}.items() if v is None]
    if missing:
        return {"executed": False, "reason": f"failed: {','.join(missing)}", "artifact": {}}

    # ---- CODE computes. No model call involved. ----
    sigma_b, rev_b = sig["uncertainty"], rev["reversibility"]
    v_over_i = float(vi["ratio"])
    sigma, rho = _SIGMA[sigma_b], _RHO[rev_b]
    # delta = opportunity cost of waiting (cash flows forgone). Must be well above zero
    # for business projects: at delta=0.02 hurdles ran 3.9-12.3, i.e. "never commit" -
    # a degenerate procedure. At r=0.04/delta=0.08 effective hurdles span 1.04-3.48.
    r, delta = 0.04, 0.08
    beta = _beta(r, delta, sigma)
    hurdle = beta / (beta - 1.0)
    hurdle_eff = 1.0 + (hurdle - 1.0) * (1.0 - rho)

    if v_over_i >= hurdle_eff:
        verdict = "COMMIT"
    elif probe["probe_available"]:
        verdict = "PROBE"
    else:
        verdict = "WAIT"

    npv_says = "COMMIT" if v_over_i >= 1.0 else "DO NOT COMMIT"
    diverges = (verdict != "COMMIT" and npv_says == "COMMIT")

    return {
        "executed": True,
        "verdict": verdict,
        "artifact": {
            "sigma_bucket": sigma_b, "sigma": sigma,
            "reversibility_bucket": rev_b, "rho": rho,
            "v_over_i": v_over_i, "r": r, "delta": delta,
            "beta": round(beta, 4), "hurdle": round(hurdle, 4),
            "hurdle_eff": round(hurdle_eff, 4), "verdict": verdict,
            "naive_npv_verdict": npv_says, "diverges_from_npv": diverges,
            "probe_available": probe["probe_available"],
        },
        "narration_fact": (
            f"Uncertainty {sigma_b} (sigma={sigma}), {rev_b} (rho={rho}). "
            f"Dixit-Pindyck hurdle beta={beta:.2f} implies committing only above a "
            f"value/outlay ratio of {hurdle_eff:.2f}; the estimated ratio is {v_over_i:.2f}. "
            f"Computed verdict: {verdict}"
            + (" (the naive NPV rule would have said COMMIT)." if diverges else ".")
        ),
    }


PROCEDURES = {
    "RCF": {"runner": run_rcf,
            "named_instruction": "Apply reference-class forecasting to this decision.",
            "label": "Reference-class forecasting"},
    "RO": {"runner": run_real_options,
           "named_instruction": "Apply a real-options commit threshold to this decision.",
           "label": "Real-options commit threshold"},
}


# Candidates 3-5 live in executed2.py and register themselves here, so every
# gate script (G1, G2, G3) picks them up without modification.
try:
    from procedures.executed2 import EXTRA_PROCEDURES
    PROCEDURES.update(EXTRA_PROCEDURES)
except ImportError:
    pass

try:
    from procedures.ttb import TTB_PROCEDURE
    PROCEDURES.update(TTB_PROCEDURE)
except ImportError:
    pass

try:
    from procedures.executed3 import EXTRA3
    PROCEDURES.update(EXTRA3)
except ImportError:
    pass
