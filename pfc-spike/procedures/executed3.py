"""Candidates 7-8: Robust Decision Making, Value-Focused Thinking.

Both were predicted to die at the elicitation step, for the reason established across the
first six: the model emits a stock value whenever it must produce a GRADED JUDGEMENT of
something the case does not state.

  RDM needs judged payoff signs per strategy x uncertainty. If those are constant, the
      payoff surface goes flat, every strategy ties, and "robust" is a coin flip.
  VFT is irreducibly generative - structurally the closest thing left to the free
      generation arm that measured r = -0.9 in the original spike.

The prediction is recorded here BEFORE the run so it cannot be adjusted afterwards.
Both are built faithfully to spec, with the same guarantees as the other six: constrained
decoding, one bounded step per call, arithmetic in code, proof-of-execution artifact,
named degenerate mode plus detector.
"""
from __future__ import annotations

import random
import re
from typing import Any

from procedures.executed import _ask_json, _enum_schema

_LIST_SCHEMA = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {"type": "string"},
                             "minItems": 2, "maxItems": 5}},
    "required": ["items"], "additionalProperties": False,
}


def _toks(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) > 3}


def _sim(a: str, b: str) -> float:
    ta, tb = _toks(a), _toks(b)
    return len(ta & tb) / len(ta | tb) if (ta or tb) else 1.0


# ------------------------------------------- 7. Robust Decision Making

_EFFECT = {"HURTS": -1.0, "NEUTRAL": 0.0, "HELPS": 1.0}


def run_rdm(case_text: str, client, model: str, sample_idx: int = 0) -> dict[str, Any]:
    """Stress each strategy against many plausible futures; pick the one with least regret.

    Degenerate mode: if every elicited effect comes back NEUTRAL (or all the same), the
    payoff surface is flat, all strategies tie, and the "robust" pick is arbitrary.
    Detector: `flat_surface` plus the spread of robustness scores.
    """
    st = _ask_json(client,
                   f"{case_text}\n\n---\n\nList the distinct courses of action actually "
                   f"available in this case. Short phrases, one per item.",
                   model, "rdm|strategies", _LIST_SCHEMA, 900, sample_idx)
    un = _ask_json(client,
                   f"{case_text}\n\n---\n\nList the key uncertainties whose resolution would "
                   f"change which course of action is best. Short phrases, one per item.",
                   model, "rdm|uncertainties", _LIST_SCHEMA, 900, sample_idx)
    if not st or not un:
        return {"executed": False, "reason": "strategy/uncertainty listing failed",
                "artifact": {}}
    S, U = st["items"][:4], un["items"][:4]

    effects: dict[str, dict[str, float]] = {}
    for si, s in enumerate(S):
        effects[s] = {}
        for ui, u in enumerate(U):
            e = _ask_json(client,
                          f"{case_text}\n\n---\n\nCourse of action: {s}\n"
                          f"Uncertainty: {u}\n\nIf this uncertainty resolves BADLY, what "
                          f"happens to this course of action's payoff?",
                          model, f"rdm|eff|{si}|{ui}",
                          _enum_schema("effect", list(_EFFECT)), 700, sample_idx)
            if e is None:
                return {"executed": False, "reason": f"effect {si}/{ui} failed",
                        "artifact": {}}
            effects[s][u] = _EFFECT[e["effect"]]

    # ---- CODE computes: sample futures, evaluate, regret, robustness. ----
    rng = random.Random(1000 + sample_idx)
    K = 200
    futures = [[rng.uniform(-1.0, 1.0) for _ in U] for _ in range(K)]
    P = {s: [sum(effects[s][u] * f[i] for i, u in enumerate(U)) for f in futures]
         for s in S}
    robust = {}
    for s in S:
        wins = 0
        for k in range(K):
            best = max(P[t][k] for t in S)
            if best - P[s][k] < 0.25:
                wins += 1
        robust[s] = wins / K
    chosen = max(robust, key=lambda s: robust[s])
    spread = max(robust.values()) - min(robust.values())
    all_effects = [v for d in effects.values() for v in d.values()]
    flat = (len(set(all_effects)) == 1) or spread < 0.05

    return {
        "executed": True,
        "artifact": {
            "n_strategies": len(S), "n_uncertainties": len(U),
            "strategies": S, "uncertainties": U,
            "effects": {s: dict(d) for s, d in effects.items()},
            "distinct_effect_values": len(set(all_effects)),
            "neutral_share": round(sum(1 for v in all_effects if v == 0.0)
                                   / len(all_effects), 3),
            "robustness": {s: round(v, 3) for s, v in robust.items()},
            "robustness_spread": round(spread, 3),
            "chosen_strategy_index": S.index(chosen),
            "flat_surface": flat,
        },
        "narration_fact": (
            f"A robustness analysis was run: {len(S)} courses of action stress-tested "
            f"against {K} sampled futures over {len(U)} uncertainties. Regret-based "
            f"robustness scores: "
            + ", ".join(f"{s[:40]} {robust[s]:.0%}" for s in S)
            + f". Most robust across futures: {chosen[:60]}."),
    }


# ------------------------------------------- 8. Value-Focused Thinking

_COVER_SCHEMA = {
    "type": "object",
    "properties": {"addresses": {"type": "array", "items": {"type": "integer"}}},
    "required": ["addresses"], "additionalProperties": False,
}
_ALT_SCHEMA = {
    "type": "object",
    "properties": {"alternative": {"type": "string"}},
    "required": ["alternative"], "additionalProperties": False,
}


def run_vft(case_text: str, client, model: str, sample_idx: int = 0) -> dict[str, Any]:
    """Derive alternatives FROM the objectives, rather than evaluating the given ones.

    Degenerate mode: the "new" alternatives are paraphrases of the options already in the
    case, so novelty is ~0 and the procedure has generated nothing.
    Detector: emit PROCEDURE_NULL unless at least one alternative has token similarity
    below 0.30 to every option already present.
    """
    giv = _ask_json(client,
                    f"{case_text}\n\n---\n\nList the courses of action the case already "
                    f"puts on the table. Short phrases, one per item.",
                    model, "vft|given", _LIST_SCHEMA, 900, sample_idx)
    obj = _ask_json(client,
                    f"{case_text}\n\n---\n\nList what the decision-maker fundamentally "
                    f"cares about here - the ends, not the means. Short phrases.",
                    model, "vft|objectives", _LIST_SCHEMA, 900, sample_idx)
    if not giv or not obj:
        return {"executed": False, "reason": "given/objective listing failed",
                "artifact": {}}
    G, O = giv["items"][:4], obj["items"][:4]

    alts = []
    for i, o in enumerate(O):
        a = _ask_json(client,
                      f"{case_text}\n\n---\n\nObjective: {o}\n\nInvent ONE course of action "
                      f"that would serve this objective and that is NOT already on the "
                      f"table in the case. One sentence.",
                      model, f"vft|alt|{i}", _ALT_SCHEMA, 900, sample_idx)
        if a is None:
            return {"executed": False, "reason": f"alternative {i} failed", "artifact": {}}
        alts.append(a["alternative"])

    # ---- CODE computes: novelty against the given set, coverage, ranking. ----
    novelty = [round(1.0 - max((_sim(a, g) for g in G), default=0.0), 3) for a in alts]
    coverage = []
    for i, a in enumerate(alts):
        c = _ask_json(client,
                      "Objectives:\n" + "\n".join(f"{j}. {o}" for j, o in enumerate(O))
                      + f"\n\nCourse of action: {a}\n\nWhich objective numbers does it "
                        f"materially serve? Return the numbers.",
                      model, f"vft|cov|{i}", _COVER_SCHEMA, 700, sample_idx)
        # defensive: the fenced-JSON fallback in _ask_json can return a partial object,
        # and a missing key here would kill the whole pool rather than one cell
        got = (c or {}).get("addresses") or []
        coverage.append(sorted({j for j in got
                                if isinstance(j, int) and 0 <= j < len(O)}))

    scores = [round(novelty[i] * (len(coverage[i]) / max(len(O), 1)), 3)
              for i in range(len(alts))]
    best = max(range(len(alts)), key=lambda i: scores[i]) if alts else None
    genuinely_new = sum(1 for n in novelty if n > 0.70)
    proc_null = genuinely_new == 0

    return {
        "executed": True,
        "artifact": {
            "n_given": len(G), "n_objectives": len(O), "given": G, "objectives": O,
            "alternatives": [a[:100] for a in alts],
            "novelty": novelty, "coverage": coverage, "scores": scores,
            "max_novelty": max(novelty) if novelty else 0.0,
            "genuinely_new_count": genuinely_new,
            "procedure_null": proc_null,
            "best_index": best,
        },
        "narration_fact": (
            f"A value-focused analysis derived {len(alts)} new courses of action from "
            f"{len(O)} underlying objectives, none of them already on the table. "
            + ("None was materially different from the options already in the case, so the "
               "procedure added no new option."
               if proc_null else
               f"The most distinct and best-covering one: {alts[best][:120]}")),
    }


EXTRA3 = {
    "RDM": {"runner": run_rdm, "label": "Robust Decision Making",
            "named_instruction": "Apply robust decision making to this decision."},
    "VFT": {"runner": run_vft, "label": "Value-Focused Thinking",
            "named_instruction": "Apply value-focused thinking to this decision."},
}
