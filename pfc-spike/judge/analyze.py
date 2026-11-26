"""Analysis over the raw judging artifacts. Pure computation: no model calls.

    python -m judge.analyze [--runs PATH] [--indir DIR] [--out PATH]

This module computes numbers and prints tables. It deliberately contains **no
verdict language** — no "confirm", no "kill", no "the scaffold works". The
orchestrator writes the verdict from these numbers; mixing the two would let a
framing decision hide inside the statistics.

Rules it holds itself to:
- every reported number carries its n;
- nothing is printed that cannot be traced back to a raw record;
- no numpy, no scipy — bootstrap and Bradley-Terry are implemented here in
  plain Python so the whole chain is auditable in one file.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from harness.io import load_config, read_jsonl, resolve

from judge._common import (NATURAL_KEYS, RUBRIC_AXES, dedupe_records,
                           stable_seed)

try:  # single source of truth for published prices lives in the client
    from harness.model_client import _API_PRICES as MODEL_PRICES
except ImportError:  # pragma: no cover - defensive only
    MODEL_PRICES = {"claude-opus-5": (15.0, 75.0), "claude-sonnet-5": (3.0, 15.0)}

BOOT_B = 2000          # resamples for mean / difference CIs
BOOT_B_BT = 300        # resamples for Bradley-Terry strengths (refit each time)
BOOT_SEED = 20250821

# A cost-ratio flag computed from two calls is noise. Below this many calls
# carrying a usage blob, the ratio is reported but never flagged.
MIN_USAGE_N = 10

# The ablation is a NESTED design, not five independent systems. C2, C3 and C4
# share the same generated candidate framings for a given (case_id, sample_idx):
# C3 inherits C2's choice, C4 inherits C3's critique. Only C0 and C1 are fully
# independent draws.
#
# A delta is PAIRED only when BOTH sides sit inside the nested subgraph, i.e.
# only when the two conditions genuinely share a candidate set for that cell:
#
#   C0->C1  unpaired      C1->C2  unpaired      C2->C3  PAIRED
#   C0->C2  unpaired      C0->C3  unpaired      C3->C4  PAIRED
#   C0->C4  unpaired
#
# C1->C2 is deliberately UNPAIRED. C1 constructs its framing independently and
# shares nothing with C2, so pairing there would match two independent draws on
# case id alone, understate the true variance, and produce a falsely tight CI on
# one of the deltas the report leans on. "Same case" is not "same candidate set".
#
# Bradley-Terry assumes independent comparisons, which the nesting violates for
# the C2/C3/C4 subgraph. It is still fitted, but carries a caveat flag, and the
# plain swap-averaged win rates (which make no such assumption) are reported
# alongside it.
#
# Encoded here as a constant because judge/ never reads conditions/ and cannot
# discover the nesting for itself. Reported by the condition engineer.
NESTED_SUBGRAPH = ["C2", "C3", "C4"]
PAIRED_BASIS = ("both sides sit in the nested subgraph and share generated "
                "candidate framings per (case_id, sample_idx); matched within "
                "case, sample and judge")
UNPAIRED_BASIS = ("independent draws: at least one side constructs its framing "
                  "independently and shares no candidate set with the other, so "
                  "the two arms are resampled separately")


def is_paired_step(a: str, b: str) -> bool:
    """Paired only when BOTH conditions share a candidate set. See above."""
    return a in NESTED_SUBGRAPH and b in NESTED_SUBGRAPH


# ============================================================ pure statistics

def mean(xs: Iterable[float]) -> float | None:
    xs = list(xs)
    return (sum(xs) / len(xs)) if xs else None


def sd(xs: Iterable[float]) -> float | None:
    """Sample standard deviation (ddof=1). None for n<2 — never silently 0."""
    xs = list(xs)
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def bootstrap_ci(values: list[float], b: int = BOOT_B, alpha: float = 0.05,
                 seed: int = BOOT_SEED) -> list[float | None]:
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return [None, None]
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(b):
        means.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[max(0, int((alpha / 2) * b))]
    hi = means[min(b - 1, int((1 - alpha / 2) * b))]
    return [round(lo, 4), round(hi, 4)]


def bootstrap_diff_ci(a: list[float], b_vals: list[float], b: int = BOOT_B,
                      alpha: float = 0.05, seed: int = BOOT_SEED
                      ) -> list[float | None]:
    """CI for mean(b_vals) - mean(a). Independent resampling of each arm."""
    if len(a) < 2 or len(b_vals) < 2:
        return [None, None]
    rng = random.Random(seed)
    na, nb = len(a), len(b_vals)
    diffs = []
    for _ in range(b):
        ma = sum(a[rng.randrange(na)] for _ in range(na)) / na
        mb = sum(b_vals[rng.randrange(nb)] for _ in range(nb)) / nb
        diffs.append(mb - ma)
    diffs.sort()
    lo = diffs[max(0, int((alpha / 2) * b))]
    hi = diffs[min(b - 1, int((1 - alpha / 2) * b))]
    return [round(lo, 4), round(hi, 4)]


def bootstrap_paired_diff_ci(pairs: list[tuple[float, float]], b: int = BOOT_B,
                             alpha: float = 0.05, seed: int = BOOT_SEED
                             ) -> list[float | None]:
    """CI for the mean within-pair difference (b - a). Resamples the DIFFERENCES.

    Correct estimator for the nested ablation: C3's answer for a case is not an
    independent draw from C2's, so resampling the two arms separately would throw
    away the pairing and inflate the interval.
    """
    diffs0 = [bv - av for av, bv in pairs]
    if len(diffs0) < 2:
        return [None, None]
    rng = random.Random(seed)
    n = len(diffs0)
    means = []
    for _ in range(b):
        means.append(sum(diffs0[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[max(0, int((alpha / 2) * b))]
    hi = means[min(b - 1, int((1 - alpha / 2) * b))]
    return [round(lo, 4), round(hi, 4)]


def jaccard(a: set[str], b: set[str]) -> float | None:
    if not a and not b:
        return None
    u = len(a | b)
    return (len(a & b) / u) if u else None


def median(xs: Iterable[float]) -> float | None:
    v = sorted(float(x) for x in xs)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2.0


def _ranks(xs: list[float]) -> list[float]:
    """Average ranks, ties shared — required for Spearman on scores with ties."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float | None:
    """Rank-order correlation. Robust to the rubric's 1-7 discreteness and to a
    few very long outputs dragging a Pearson fit."""
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    return pearson(_ranks(list(xs)), _ranks(list(ys)))


def pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return None
    return round(sxy / math.sqrt(sxx * syy), 4)


def bradley_terry(wins: dict[str, float], counts: dict[tuple[str, str], float],
                  iters: int = 500, tol: float = 1e-9,
                  smoothing: float = 1.0) -> dict[str, Any]:
    """Bradley-Terry strengths by iterative MM updates (Hunter 2004), pure Python.

    `counts` is keyed on the ordered tuple (min, max) and holds the total number of
    comparisons between the two, in either presentation order.

    Smoothing: each observed pair gets `smoothing` extra comparisons split evenly.
    Without it a condition that never wins has strength 0 and the iteration does
    not converge; the 7-pair design (DESIGN §5) leaves little slack, so the prior
    is stated rather than hidden.
    """
    items = sorted({c for pair in counts for c in pair} | set(wins))
    if len(items) < 2:
        return {"strengths": {}, "converged": False, "iterations": 0,
                "smoothing": smoothing, "n_items": len(items)}

    w = {i: float(wins.get(i, 0.0)) for i in items}
    n = dict(counts)
    for (i, j) in list(counts):
        w[i] += smoothing / 2.0
        w[j] += smoothing / 2.0
        n[(i, j)] = n[(i, j)] + smoothing

    p = {i: 1.0 for i in items}
    converged, used = False, 0
    for it in range(1, iters + 1):
        used = it
        new = {}
        for i in items:
            denom = 0.0
            for (a, b), cnt in n.items():
                if a == i:
                    denom += cnt / (p[i] + p[b])
                elif b == i:
                    denom += cnt / (p[i] + p[a])
            new[i] = (w[i] / denom) if denom > 0 else p[i]
        # normalise to geometric mean 1 so strengths are comparable across fits
        logs = [math.log(v) for v in new.values() if v > 0]
        if logs:
            g = math.exp(sum(logs) / len(logs))
            new = {k: (v / g if g > 0 else v) for k, v in new.items()}
        delta = max(abs(new[i] - p[i]) for i in items)
        p = new
        if delta < tol:
            converged = True
            break
    return {"strengths": {k: round(v, 4) for k, v in sorted(p.items())},
            "converged": converged, "iterations": used, "smoothing": smoothing,
            "n_items": len(items)}


# ================================================================ aggregation

def _stat_block(values: list[float], extra: dict | None = None,
                seed_salt: str = "") -> dict[str, Any]:
    s = sd(values)
    return {
        "n": len(values),
        "mean": round(mean(values), 4) if values else None,
        "sd": round(s, 4) if s is not None else None,
        # stable_seed, not builtin hash(): hash() on str is salted per process,
        # which would make every bootstrap CI irreproducible across runs.
        "ci95": bootstrap_ci(values,
                             seed=BOOT_SEED + (stable_seed(seed_salt) % 9973
                                               if seed_salt else 0)),
        **(extra or {}),
    }


def _within_sample_sd(records: list[dict], valuefn) -> dict[str, Any]:
    """SD across samples inside each (case, condition[, judge]) cell, then pooled.

    This is the quantity DESIGN §2 promotes to a primary statistic: how much the
    same condition varies with itself when nothing but the sample index changes.
    """
    cells: dict[tuple, list[float]] = defaultdict(list)
    for r in records:
        v = valuefn(r)
        if v is None:
            continue
        cells[(r.get("case_id"), r.get("condition"), r.get("judge_id"))].append(float(v))
    sds = [sd(v) for v in cells.values() if len(v) >= 2]
    sds = [x for x in sds if x is not None]
    return {"pooled_within_condition_sd": round(mean(sds), 4) if sds else None,
            "n_cells_with_repeats": len(sds),
            "n_cells": len(cells)}


def analyze(cfg: dict, runs: list[dict], indir: Path,
            dedupe: bool = True) -> dict[str, Any]:
    conditions = list(cfg["run"]["conditions"])
    tiers = list(cfg["run"]["tiers"])

    # Read-time dedup, unconditionally. A re-run appends rather than replaces,
    # and two concurrent writers once produced 504 duplicate pairwise rows that
    # were indistinguishable from real judgements. Duplicates inflate n and
    # falsely narrow every interval, so they are collapsed here as well as in
    # scripts/dedupe_raw.py -- analysis must be correct even on a dirty file.
    dedup_report: dict[str, Any] = {}
    loaded: dict[str, list[dict]] = {}
    for fname, keyfn in NATURAL_KEYS.items():
        rows = read_jsonl(indir / fname)
        # --no-dedupe exists only to quantify the error duplicates would cause.
        # It must never be used to produce a reported number.
        kept, dropped = (dedupe_records(rows, keyfn) if dedupe else (rows, 0))
        loaded[fname] = kept
        dedup_report[fname] = {"rows_read": len(rows), "unique_kept": len(kept),
                               "duplicates_dropped": dropped}
    normalized = loaded["normalized.jsonl"]
    rubric = loaded["rubric.jsonl"]
    pairwise = loaded["pairwise.jsonl"]
    gts = loaded["ground_truth_scores.jsonl"]

    tier_of = {r["case_id"]: r.get("tier") for r in runs}
    for coll in (normalized, rubric, pairwise, gts):
        for r in coll:
            if not r.get("tier"):
                r["tier"] = tier_of.get(r.get("case_id"))

    out: dict[str, Any] = {
        "generated_by": "judge/analyze.py",
        "dedup": {
            **dedup_report,
            "applied": dedupe,
            "rule": ("group by natural key in file order; prefer a record with "
                     "no `error`; among those take the first. Deterministic and "
                     "reproducible, never 'whichever finished last'."),
        },
        "inputs": {
            "runs": len(runs), "normalized": len(normalized),
            "rubric_records": len(rubric), "pairwise_records": len(pairwise),
            "ground_truth_records": len(gts),
        },
        "conditions": conditions, "tiers": tiers,
    }

    # ------------------------------------------------------------- 1. rubric
    rub_norm = [r for r in rubric
                if r.get("input_variant") == "normalized" and r.get("scores")]
    rub_raw = [r for r in rubric
               if r.get("input_variant") == "raw" and r.get("scores")]

    def rub_mean(r: dict) -> float | None:
        s = r.get("scores")
        if not s:
            return None
        return sum(float(s[a]) for a in RUBRIC_AXES) / len(RUBRIC_AXES)

    rubric_block: dict[str, Any] = {
        "n_records_normalized": len(rub_norm),
        "n_records_raw_leakage": len(rub_raw),
        "n_error_records": sum(1 for r in rubric if not r.get("scores")),
        "by_tier": {}, "overall": {}, "by_judge": {}, "by_axis": {},
    }
    for tier in tiers + ["ALL"]:
        sel = rub_norm if tier == "ALL" else [r for r in rub_norm if r.get("tier") == tier]
        blk = {}
        for c in conditions:
            vals = [rub_mean(r) for r in sel if r.get("condition") == c]
            vals = [v for v in vals if v is not None]
            if not vals:
                blk[c] = {"n": 0, "mean": None, "sd": None, "ci95": [None, None]}
                continue
            b = _stat_block(vals, seed_salt=f"rub|{tier}|{c}")
            b.update(_within_sample_sd([r for r in sel if r.get("condition") == c],
                                       rub_mean))
            blk[c] = b
        if tier == "ALL":
            rubric_block["overall"] = blk
        else:
            rubric_block["by_tier"][tier] = blk

    for jid in cfg["judging"]["judges"]:
        blk = {}
        for c in conditions:
            vals = [rub_mean(r) for r in rub_norm
                    if r.get("condition") == c and r.get("judge_id") == jid]
            vals = [v for v in vals if v is not None]
            blk[c] = _stat_block(vals, seed_salt=f"rubj|{jid}|{c}")
        rubric_block["by_judge"][jid] = blk

    for axis in RUBRIC_AXES:
        blk = {}
        for c in conditions:
            vals = [float(r["scores"][axis]) for r in rub_norm
                    if r.get("condition") == c and axis in (r.get("scores") or {})]
            blk[c] = _stat_block(vals, seed_salt=f"ax|{axis}|{c}")
        rubric_block["by_axis"][axis] = blk
    out["rubric"] = rubric_block

    # ----------------------------------------------------------- 2. pairwise
    pw_ok = [r for r in pairwise if r.get("winner")]
    pw_block: dict[str, Any] = {
        "n_records": len(pairwise),
        "n_usable": len(pw_ok),
        "n_error_records": len(pairwise) - len(pw_ok),
        "pair_set": [list(p) for p in cfg["judging"]["pairwise_pairs"]],
        "sample_idx": cfg["judging"]["pairwise_sample_idx"],
        "position_swap": bool(cfg["judging"].get("position_swap", True)),
        "by_tier": {},
    }

    def credit(rec: dict, cond: str) -> float:
        """Win credit for `cond` in one comparison. A tie splits the point."""
        if rec.get("confidence") == "tie":
            return 0.5
        return 1.0 if rec.get("winner") == cond else 0.0

    for tier in tiers + ["ALL"]:
        sel = pw_ok if tier == "ALL" else [r for r in pw_ok if r.get("tier") == tier]
        matrix: dict[str, dict[str, Any]] = defaultdict(dict)
        wins: dict[str, float] = defaultdict(float)
        counts: dict[tuple[str, str], float] = defaultdict(float)
        pair_vals: dict[tuple[str, str], list[float]] = defaultdict(list)

        for rec in sel:
            pair = list(rec.get("pair") or [])
            if len(pair) != 2:
                continue
            a, b = pair
            key = (min(a, b), max(a, b))
            ca = credit(rec, a)
            wins[a] += ca
            wins[b] += 1.0 - ca
            counts[key] += 1.0
            pair_vals[key].append(credit(rec, key[0]))

        for (a, b), vals in sorted(pair_vals.items()):
            wr = mean(vals)
            matrix[a][b] = {"win_rate": round(wr, 4) if wr is not None else None,
                            "n": len(vals), "ci95": bootstrap_ci(
                                vals, seed=BOOT_SEED + len(vals))}
            matrix[b][a] = {"win_rate": round(1 - wr, 4) if wr is not None else None,
                            "n": len(vals), "ci95": [
                                (round(1 - x, 4) if x is not None else None)
                                for x in reversed(bootstrap_ci(
                                    vals, seed=BOOT_SEED + len(vals)))]}

        bt = bradley_terry(dict(wins), dict(counts))
        bt["bootstrap_ci95"] = _bt_bootstrap(sel, credit)
        # Bradley-Terry assumes independent comparisons. The nested design
        # violates that for the C2/C3/C4 subgraph, which share generated
        # framings. The fit is still informative as a ranking, but its intervals
        # are optimistic; win_rate_matrix above carries no such assumption and is
        # the safer number to quote.
        bt["bt_independence_caveat"] = True
        bt["bt_independence_note"] = (
            "Comparisons among " + ", ".join(NESTED_SUBGRAPH) + " are not "
            "independent (" + PAIRED_BASIS + "). Strengths remain usable as an "
            "ordering; the CIs are optimistic. Prefer the swap-averaged "
            "win_rate_matrix where a single pair is the question.")
        pw_block_tier = {
            "n_comparisons": len(sel),
            "win_rate_matrix": {k: dict(v) for k, v in sorted(matrix.items())},
            "bradley_terry": bt,
        }
        if tier == "ALL":
            pw_block["overall"] = pw_block_tier
        else:
            pw_block["by_tier"][tier] = pw_block_tier

    # position bias + order-flip + inter-judge agreement on pairwise
    pos1 = [1.0 if r.get("position_of_winner") == 1 else 0.0
            for r in pw_ok if r.get("position_of_winner")]
    pw_block["position_bias"] = {
        "share_won_from_position_1": round(mean(pos1), 4) if pos1 else None,
        "n": len(pos1),
        "note": "0.5 means no position bias; both orders are presented per judge.",
    }
    by_judge_pos = {}
    for jid in cfg["judging"]["judges"]:
        v = [1.0 if r.get("position_of_winner") == 1 else 0.0
             for r in pw_ok if r.get("judge_id") == jid and r.get("position_of_winner")]
        by_judge_pos[jid] = {"share_won_from_position_1": round(mean(v), 4) if v else None,
                             "n": len(v)}
    pw_block["position_bias"]["by_judge"] = by_judge_pos

    flips: list[float] = []
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for r in pw_ok:
        grouped[(r["case_id"], tuple(r["pair"]), r["judge_id"],
                 r.get("sample_idx"))].append(r)
    for _k, recs in grouped.items():
        if len(recs) == 2:
            flips.append(0.0 if recs[0]["winner"] == recs[1]["winner"] else 1.0)
    pw_block["order_flip_rate"] = {
        "rate": round(mean(flips), 4) if flips else None, "n": len(flips),
        "note": "share of (case,pair,judge) cells whose winner changed when the "
                "two answers swapped position. High = position bias, not signal.",
    }
    out["pairwise"] = pw_block

    # ------------------------------------------------------- 3. ground truth
    gt_ok = [r for r in gts if r.get("score") is not None]
    gt_block: dict[str, Any] = {
        "n_records": len(gts), "n_usable": len(gt_ok),
        "n_error_records": len(gts) - len(gt_ok),
        "n_degenerate_auto_zero": sum(1 for r in gts if r.get("degenerate_input")),
        "n_without_avoidance_test": sum(
            1 for r in gts if r.get("avoidance_test_available") is False),
        "by_tier": {}, "overall": {},
    }
    for tier in tiers + ["ALL"]:
        sel = gt_ok if tier == "ALL" else [r for r in gt_ok if r.get("tier") == tier]
        blk = {}
        for c in conditions:
            rs = [r for r in sel if r.get("condition") == c]
            scores = [float(r["score"]) for r in rs]
            ki = [float(r["identified_key_insight"]) for r in rs
                  if r.get("identified_key_insight") is not None]
            av = [float(r["would_have_avoided_failure"]) for r in rs
                  if r.get("would_have_avoided_failure") is not None]
            trap = [1.0 if r.get("fell_for_wrong_framing") else 0.0 for r in rs
                    if r.get("fell_for_wrong_framing") is not None]
            b = _stat_block(scores, seed_salt=f"gt|{tier}|{c}")
            b.update(_within_sample_sd(rs, lambda r: r.get("score")))
            b["identified_key_insight"] = {
                "n": len(ki), "mean": round(mean(ki), 4) if ki else None}
            b["would_have_avoided_failure"] = {
                "n": len(av), "mean": round(mean(av), 4) if av else None}
            b["fell_for_wrong_framing_rate"] = {
                "n": len(trap), "rate": round(mean(trap), 4) if trap else None,
                "ci95": bootstrap_ci(trap, seed=BOOT_SEED + 17)}
            blk[c] = b
        if tier == "ALL":
            gt_block["overall"] = blk
        else:
            gt_block["by_tier"][tier] = blk
    out["ground_truth"] = gt_block

    # --------------------------------------------------- 4. output contract
    contract_block: dict[str, Any] = {"by_condition": {}, "by_tier": {}}
    for c in conditions:
        rs = [n for n in normalized if n.get("condition") == c]
        comp = [1.0 if (n.get("contract") or {}).get("compliant") else 0.0 for n in rs]
        rec_ = [1.0 if (n.get("contract") or {}).get("has_recommendation") else 0.0
                for n in rs]
        cmm = [1.0 if (n.get("contract") or {}).get("has_change_my_mind") else 0.0
               for n in rs]
        npred = [float((n.get("contract") or {}).get("n_predictions") or 0) for n in rs]
        contract_block["by_condition"][c] = {
            "n": len(rs),
            "compliance_rate": round(mean(comp), 4) if comp else None,
            "ci95": bootstrap_ci(comp, seed=BOOT_SEED + 3),
            "has_recommendation_rate": round(mean(rec_), 4) if rec_ else None,
            "has_change_my_mind_rate": round(mean(cmm), 4) if cmm else None,
            "mean_n_predictions": round(mean(npred), 4) if npred else None,
            "n_degenerate_inputs": sum(1 for n in rs if n.get("degenerate_input")),
        }
    for tier in tiers:
        blk = {}
        for c in conditions:
            rs = [n for n in normalized
                  if n.get("condition") == c and n.get("tier") == tier]
            comp = [1.0 if (n.get("contract") or {}).get("compliant") else 0.0
                    for n in rs]
            blk[c] = {"n": len(rs),
                      "compliance_rate": round(mean(comp), 4) if comp else None}
        contract_block["by_tier"][tier] = blk
    out["output_contract"] = contract_block

    # --------------------------------- 5. normalizer laundering audit (mine)
    laund: dict[str, Any] = {"by_condition": {}, "flag_totals": defaultdict(int),
                             "n": len(normalized)}
    for c in conditions:
        rs = [n for n in normalized if n.get("condition") == c]
        flagged = [1.0 if n.get("laundering_flags") else 0.0 for n in rs]
        sharp = [1.0 if any(f.endswith("_materialized")
                            for f in (n.get("laundering_flags") or [])) else 0.0
                 for n in rs]
        exp = [float(n.get("expansion_ratio") or 0.0) for n in rs
               if n.get("expansion_ratio") is not None and not n.get("degenerate_input")]
        trunc = [1.0 if "truncated" in (n.get("laundering_flags") or []) else 0.0
                 for n in rs if not n.get("degenerate_input")]
        loss = [float(n.get("lost_content_word_frac") or 0.0) for n in rs
                if not n.get("degenerate_input")]
        rawwc = [float(n.get("raw_word_count") or 0.0) for n in rs
                 if not n.get("degenerate_input")]
        normwc = [float(n.get("normalized_word_count") or 0.0) for n in rs
                  if not n.get("degenerate_input")]
        laund["by_condition"][c] = {
            "n": len(rs),
            "any_flag_rate": round(mean(flagged), 4) if flagged else None,
            "materialized_rate": round(mean(sharp), 4) if sharp else None,
            "truncation_rate": round(mean(trunc), 4) if trunc else None,
            "mean_expansion_ratio": round(mean(exp), 4) if exp else None,
            "mean_lost_content_word_frac": round(mean(loss), 4) if loss else None,
            "mean_raw_word_count": round(mean(rawwc), 1) if rawwc else None,
            "mean_normalized_word_count": round(mean(normwc), 1) if normwc else None,
            "n_normalizer_fallback": sum(1 for n in rs if n.get("normalizer_fallback")),
        }
    for n in normalized:
        for f in (n.get("laundering_flags") or []):
            laund["flag_totals"][f] += 1
    laund["flag_totals"] = dict(laund["flag_totals"])
    laund["note"] = (
        "Two directions of the same validity failure (DESIGN §6). "
        "materialized_rate is laundering: the raw output lacked a recommendation / "
        "prediction / change-my-mind and the normalized text has one. "
        "truncation_rate is laundering inverted: normalized is under 60% of the raw "
        "word count, so content was dropped. output_limits.normalizer_max_tokens is "
        "set above the condition word cap precisely so this should never fire; a "
        "non-zero rate means re-filing is deleting content and the scores below it "
        "are measuring the normalizer. Under provider=mock the normalizer returns a "
        "canned answer, so all these flags fire by construction and are evidence "
        "about the detector, not about the real normalizer.")
    out["normalizer_audit"] = laund

    # ------------------------------------------------- 6. cost, latency, QPD
    cost_block: dict[str, Any] = {"by_condition": {}, "currency_note":
                                  "subscription-equivalent USD (DESIGN §1)"}
    gt_mean_by_cond = {
        c: out["ground_truth"]["overall"].get(c, {}).get("mean") for c in conditions}
    for c in conditions:
        rs = [r for r in runs if r.get("condition") == c]
        costs = [float(r.get("cost_usd") or 0.0) for r in rs]
        lat = [float(r.get("latency_ms") or 0.0) for r in rs]
        ncalls = [float(r.get("n_calls") or 0) for r in rs]
        mc = mean(costs)
        q = gt_mean_by_cond.get(c)
        qpd = (round(q / mc, 2) if (q is not None and mc and mc > 0) else None)
        cost_block["by_condition"][c] = {
            "n": len(rs),
            "mean_cost_usd": round(mc, 6) if mc is not None else None,
            "total_cost_usd": round(sum(costs), 6),
            "mean_latency_ms": round(mean(lat), 1) if lat else None,
            "mean_n_calls": round(mean(ncalls), 3) if ncalls else None,
            "n_errored_runs": sum(1 for r in rs if r.get("error")),
            "ground_truth_score_per_usd": qpd,
            "quality_per_dollar_note": (
                None if qpd is not None
                else "undefined: mean measured cost is 0 (mock provider) or no "
                     "ground-truth score available"),
        }
    # cost ratio vs C0 — the ">5x cost" test is a ratio, so it survives the
    # subscription/API distinction (DESIGN §1)
    c0_cost = cost_block["by_condition"].get(conditions[0], {}).get("mean_cost_usd")
    for c in conditions:
        mc = cost_block["by_condition"][c]["mean_cost_usd"]
        cost_block["by_condition"][c]["cost_ratio_vs_" + conditions[0]] = (
            round(mc / c0_cost, 3) if (c0_cost and mc is not None and c0_cost > 0)
            else None)
    out["cost"] = cost_block

    # ------------------------------------------------------ 7. ablation deltas
    def rubric_values(c: str, tier: str | None = None) -> list[float]:
        return [v for v in (rub_mean(r) for r in rub_norm
                            if r.get("condition") == c
                            and (tier is None or r.get("tier") == tier))
                if v is not None]

    def gt_values(c: str, tier: str | None = None) -> list[float]:
        return [float(r["score"]) for r in gt_ok
                if r.get("condition") == c and (tier is None or r.get("tier") == tier)]

    def trap_values(c: str, tier: str | None = None) -> list[float]:
        return [1.0 if r.get("fell_for_wrong_framing") else 0.0 for r in gt_ok
                if r.get("condition") == c and (tier is None or r.get("tier") == tier)
                and r.get("fell_for_wrong_framing") is not None]

    def contract_values(c: str, tier: str | None = None) -> list[float]:
        return [1.0 if (n.get("contract") or {}).get("compliant") else 0.0
                for n in normalized
                if n.get("condition") == c and (tier is None or n.get("tier") == tier)]

    metric_fns = {
        "rubric_mean": rubric_values,
        "ground_truth_score": gt_values,
        "fell_for_wrong_framing_rate": trap_values,
        "contract_compliance": contract_values,
    }

    # Paired series: same (case, sample[, judge]) cell, two conditions.
    def paired_series(records, a: str, b: str, valuefn, keyfn
                      ) -> list[tuple[float, float]]:
        va: dict[tuple, float] = {}
        vb: dict[tuple, float] = {}
        for r in records:
            v = valuefn(r)
            if v is None:
                continue
            if r.get("condition") == a:
                va[keyfn(r)] = float(v)
            elif r.get("condition") == b:
                vb[keyfn(r)] = float(v)
        return [(va[k], vb[k]) for k in sorted(set(va) & set(vb), key=str)]

    def key_csj(r):   # case, sample, judge — rubric has one row per judge
        return (r.get("case_id"), r.get("sample_idx"), r.get("judge_id"))

    def key_cs(r):
        return (r.get("case_id"), r.get("sample_idx"))

    paired_sources = {
        "rubric_mean": (rub_norm, rub_mean, key_csj),
        "ground_truth_score": (gt_ok, lambda r: r.get("score"), key_cs),
        "fell_for_wrong_framing_rate": (
            gt_ok,
            lambda r: (None if r.get("fell_for_wrong_framing") is None
                       else (1.0 if r["fell_for_wrong_framing"] else 0.0)),
            key_cs),
        "contract_compliance": (
            normalized,
            lambda r: 1.0 if (r.get("contract") or {}).get("compliant") else 0.0,
            key_cs),
    }

    ablation: dict[str, Any] = {
        "adjacent": {}, "vs_baseline": {}, "baseline": conditions[0],
        "design": "nested",
        "paired_steps": [f"{a}->{b}" for a, b in zip(conditions, conditions[1:])
                         if is_paired_step(a, b)],
        "design_note": (
            "A step is PAIRED only when BOTH sides sit in the nested subgraph ("
            + ", ".join(NESTED_SUBGRAPH) + ") and therefore share a candidate set: "
            + PAIRED_BASIS + ". Every other step, including C1->C2, uses an "
            "unpaired bootstrap: " + UNPAIRED_BASIS + ". C1 constructs its framing "
            "independently and shares nothing with C2, so pairing there would "
            "match two independent draws on case id alone and produce a falsely "
            "tight CI. Every delta carries `paired` and `paired_basis` so the two "
            "kinds are never mixed."),
    }
    for mname, fn in metric_fns.items():
        recs, valuefn, keyfn = paired_sources[mname]
        adj = {}
        for i in range(len(conditions) - 1):
            a, b = conditions[i], conditions[i + 1]
            va, vb = fn(a), fn(b)
            ma, mb = mean(va), mean(vb)
            is_paired = is_paired_step(a, b)
            entry: dict[str, Any] = {
                "n_a": len(va), "n_b": len(vb),
                "mean_a": round(ma, 4) if ma is not None else None,
                "mean_b": round(mb, 4) if mb is not None else None,
                "paired": is_paired,
                "paired_basis": PAIRED_BASIS if is_paired else UNPAIRED_BASIS,
            }
            if is_paired:
                pairs = paired_series(recs, a, b, valuefn, keyfn)
                pd = [y - x for x, y in pairs]
                entry.update({
                    "n_pairs": len(pairs),
                    "delta": round(mean(pd), 4) if pd else None,
                    "ci95": bootstrap_paired_diff_ci(pairs, seed=BOOT_SEED + i),
                    "sd_of_paired_differences": (round(sd(pd), 4)
                                                 if sd(pd) is not None else None),
                })
            else:
                entry.update({
                    "n_pairs": None,
                    "delta": (round(mb - ma, 4)
                              if (ma is not None and mb is not None) else None),
                    "ci95": bootstrap_diff_ci(va, vb, seed=BOOT_SEED + i),
                })
            adj[f"{a}->{b}"] = entry
        ablation["adjacent"][mname] = adj

        base = conditions[0]
        vb0 = fn(base)
        vs = {}
        for c in conditions[1:]:
            vc = fn(c)
            m0, mc_ = mean(vb0), mean(vc)
            # Every baseline comparison is unpaired: C0 shares no candidate set
            # with anything.
            vs[f"{base}->{c}"] = {
                "n_a": len(vb0), "n_b": len(vc),
                "paired": False,
                "paired_basis": UNPAIRED_BASIS,
                "n_pairs": None,
                "delta": (round(mc_ - m0, 4)
                          if (m0 is not None and mc_ is not None) else None),
                "ci95": bootstrap_diff_ci(vb0, vc, seed=BOOT_SEED + 7),
            }
        ablation["vs_baseline"][mname] = vs
    out["ablation"] = ablation

    # -------------------------------------------------- 8. variance vs deltas
    variance: dict[str, Any] = {"by_metric": {}}
    within_sources = {
        "rubric_mean": (_within_sample_sd(rub_norm, rub_mean)),
        "ground_truth_score": (_within_sample_sd(gt_ok, lambda r: r.get("score"))),
    }
    for mname in ("rubric_mean", "ground_truth_score"):
        w = within_sources[mname]
        deltas = [abs(d["delta"]) for d in ablation["adjacent"][mname].values()
                  if d["delta"] is not None]
        max_delta = max(deltas) if deltas else None
        pooled = w["pooled_within_condition_sd"]
        swamped = (pooled is not None and max_delta is not None and pooled > max_delta)
        variance["by_metric"][mname] = {
            "pooled_within_condition_sd": pooled,
            "n_cells_with_repeats": w["n_cells_with_repeats"],
            "max_abs_adjacent_delta": (round(max_delta, 4)
                                       if max_delta is not None else None),
            "ratio_sd_over_max_delta": (round(pooled / max_delta, 3)
                                        if (pooled and max_delta) else None),
            "swamped": swamped,
        }
    primary = variance["by_metric"]["ground_truth_score"]
    fallback = variance["by_metric"]["rubric_mean"]
    chosen = primary if primary["pooled_within_condition_sd"] is not None else fallback
    variance["primary_metric"] = ("ground_truth_score"
                                  if chosen is primary else "rubric_mean")
    variance["note"] = (
        "Within-condition SD is measured across sample_idx inside a fixed "
        "(case, condition[, judge]) cell — the same condition varying with itself. "
        "It is compared against the largest adjacent ablation delta. DESIGN §2 "
        "promotes this to a primary statistic because temperature is uncontrolled.")
    out["variance"] = variance
    out["variance_swamps_deltas"] = bool(chosen["swamped"])

    # ----------------------------------------- 8b. length as a live confound
    #
    # Every condition receives an identical word-budget instruction, and
    # compliance differs systematically by rung (measured on the Tier-S smoke:
    # C0 826 words, C4 1322). The instruction is held constant deliberately —
    # forcing the scaffolds to compress would cripple the mechanism under test —
    # so differential verbosity is data, not noise. But it means length is
    # confounded with condition on every judge-derived metric, and the report has
    # to be able to say whether the judges were paying for words.
    #
    # Three questions, in increasing order of decision-relevance:
    #   1. do longer answers score higher?      (correlation)
    #   2. is that true WITHIN a condition, or only because longer conditions
    #      also happen to score differently?    (within-condition correlation)
    #   3. in a head-to-head, does the longer answer win?  (pairwise rate)
    # (3) is the one that matters: it is measured on the judges' actual choice
    # rather than on a score they assigned, so it survives noise in (1) and (2).
    wc_by_run = {
        n["run_id"]: {
            "raw": n.get("raw_word_count"),
            "normalized": n.get("normalized_word_count"),
            "condition": n.get("condition"), "tier": n.get("tier"),
            "degenerate": bool(n.get("degenerate_input")),
        } for n in normalized}

    def _len_pairs(records, which: str, judge: str | None = None
                   ) -> list[tuple[float, float, str]]:
        """(word_count, mean_score, condition), degenerate rows excluded.

        A zero-word answer scoring low is absence of content, not length
        sensitivity, so it would bias the correlation toward a false positive.
        """
        out_: list[tuple[float, float, str]] = []
        for r in records:
            if judge and r.get("judge_id") != judge:
                continue
            w = wc_by_run.get(r.get("run_id"))
            if not w or w["degenerate"]:
                continue
            wc = w[which]
            sc = rub_mean(r)
            if wc is None or sc is None or wc <= 0:
                continue
            out_.append((float(wc), float(sc), w["condition"]))
        return out_

    def _undefined_reason(xs: list[float], ys: list[float]) -> str | None:
        """Say WHY a correlation is null, so a blank cell in the report is never
        mistaken for a bug or for a measured zero."""
        if len(xs) < 3:
            return f"n={len(xs)} below the minimum of 3"
        if len(set(xs)) < 2:
            return "no variance in word count (all outputs the same length)"
        if len(set(ys)) < 2:
            return "no variance in score"
        return None

    def _corr_block(trips: list[tuple[float, float, str]]) -> dict[str, Any]:
        xs = [t[0] for t in trips]
        ys = [t[1] for t in trips]
        blk = {"n": len(trips), "pearson_r": pearson(xs, ys),
               "spearman_rho": spearman(xs, ys)}
        if blk["pearson_r"] is None:
            blk["undefined_reason"] = _undefined_reason(xs, ys)
        return blk

    def _within_condition_overall(trips) -> dict[str, Any]:
        """Pooled within-condition correlation: centre each variable on its own
        condition mean, then correlate. This removes all between-condition
        variation, so it cannot be driven by conditions simply differing in
        length and score — which is exactly how a pooled correlation misleads."""
        by_c: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for w, s, c in trips:
            by_c[c].append((w, s))
        cx, cy = [], []
        for _c, vals in by_c.items():
            if len(vals) < 2:
                continue
            mw = sum(v[0] for v in vals) / len(vals)
            ms = sum(v[1] for v in vals) / len(vals)
            for w, s in vals:
                cx.append(w - mw)
                cy.append(s - ms)
        blk = {"n": len(cx), "n_conditions": len(by_c),
               "pearson_r": pearson(cx, cy), "spearman_rho": spearman(cx, cy)}
        if blk["pearson_r"] is None:
            blk["undefined_reason"] = _undefined_reason(cx, cy)
        return blk

    length_bias: dict[str, Any] = {
        "score_source": "rubric mean_score, input_variant=normalized",
        "note": ("`raw` is the condition's own output length, which is what the "
                 "orchestrator measured and what differs by rung. `normalized` is "
                 "the length the judge actually read in rubric and pairwise mode. "
                 "Both are reported; they should move together, and a divergence "
                 "means the normalizer is compressing unevenly by condition."),
        "by_length_measure": {},
    }
    for which in ("raw", "normalized"):
        trips = _len_pairs(rub_norm, which)
        per_cond = {}
        for c in conditions:
            sub = [t for t in trips if t[2] == c]
            per_cond[c] = _corr_block(sub)
        blk: dict[str, Any] = {
            "pooled": _corr_block(trips),
            "within_condition": per_cond,
            "within_condition_overall": _within_condition_overall(trips),
            "by_judge": {},
        }
        for jid in cfg["judging"]["judges"]:
            jt = _len_pairs(rub_norm, which, judge=jid)
            blk["by_judge"][jid] = {
                "pooled": _corr_block(jt),
                "within_condition_overall": _within_condition_overall(jt),
                "within_condition": {c: _corr_block([t for t in jt if t[2] == c])
                                     for c in conditions},
            }
        length_bias["by_length_measure"][which] = blk
    out["length_bias"] = length_bias

    # ------------------------------------------ length distribution per cell
    length_by_condition: dict[str, Any] = {"by_tier": {}, "overall": {},
                                           "excludes_degenerate": True}
    for tier in tiers + ["ALL"]:
        blk = {}
        for c in conditions:
            rows = [w for w in wc_by_run.values()
                    if w["condition"] == c and not w["degenerate"]
                    and (tier == "ALL" or w["tier"] == tier)]
            entry: dict[str, Any] = {"n": len(rows)}
            for which in ("raw", "normalized"):
                v = [float(r[which]) for r in rows if r[which] is not None]
                s = sd(v)
                entry[f"{which}_word_count"] = {
                    "n": len(v),
                    "mean": round(mean(v), 1) if v else None,
                    "median": round(median(v), 1) if v else None,
                    "sd": round(s, 1) if s is not None else None,
                }
            blk[c] = entry
        if tier == "ALL":
            length_by_condition["overall"] = blk
        else:
            length_by_condition["by_tier"][tier] = blk
    base_len = (length_by_condition["overall"].get(conditions[0], {})
                .get("raw_word_count", {}).get("mean"))
    for c in conditions:
        m = (length_by_condition["overall"].get(c, {})
             .get("raw_word_count", {}).get("mean"))
        length_by_condition["overall"][c]["raw_length_ratio_vs_" + conditions[0]] = (
            round(m / base_len, 3) if (base_len and m) else None)
    out["length_by_condition"] = length_by_condition

    # --------------------------------- pairwise: does the longer answer win?
    #
    # Measured on the judges' actual choice rather than on an assigned score, so
    # it stays informative when the correlations are noisy. Swap-averaged over
    # the two presentation orders so position bias cannot leak into it.
    run_by_cell = {(n["case_id"], n["condition"], int(n["sample_idx"])): n["run_id"]
                   for n in normalized}

    def _run_for(rec: dict, cond: str) -> str | None:
        return run_by_cell.get(
            (rec.get("case_id"), cond, int(rec.get("sample_idx") or 0)))

    def _longer_wins(which: str, exclude: set | None = None) -> dict[str, Any]:
        cells: dict[tuple, list[float]] = defaultdict(list)
        n_equal = 0
        for rec in pw_ok:
            order = list(rec.get("presented_order") or [])
            if len(order) != 2:
                continue
            if exclude and (set(rec.get("pair") or []) & exclude):
                continue
            wa = wc_by_run.get(_run_for(rec, order[0]))
            wb = wc_by_run.get(_run_for(rec, order[1]))
            if not wa or not wb or wa["degenerate"] or wb["degenerate"]:
                continue
            la, lb = wa[which], wb[which]
            if la is None or lb is None or la <= 0 or lb <= 0:
                continue
            if la == lb:
                n_equal += 1
                continue
            longer = order[0] if la > lb else order[1]
            if rec.get("confidence") == "tie":
                credit = 0.5
            else:
                credit = 1.0 if rec.get("winner") == longer else 0.0
            cells[(rec["case_id"], tuple(rec["pair"]), rec["judge_id"],
                   rec.get("sample_idx"))].append(credit)
        per_cell = [mean(v) for v in cells.values() if v]
        flat = [c for v in cells.values() for c in v]
        return {
            "rate": round(mean(per_cell), 4) if per_cell else None,
            "n": len(per_cell),
            "n_comparisons": len(flat),
            "rate_unaveraged": round(mean(flat), 4) if flat else None,
            "n_excluded_equal_length": n_equal,
            "ci95": bootstrap_ci(per_cell, seed=BOOT_SEED + 23),
            # complement, with its interval flipped to match the point estimate.
            # A shorter-wins rate printed beside a longer-wins CI is a bug that
            # reads as a real inconsistency, so both are derived here together.
            "shorter_wins_rate": (round(1 - mean(per_cell), 4)
                                  if per_cell else None),
            "shorter_wins_rate_unaveraged": (round(1 - mean(flat), 4)
                                             if flat else None),
            "shorter_wins_ci95": ([round(1 - x, 4) for x in
                                   reversed(bootstrap_ci(
                                       per_cell, seed=BOOT_SEED + 23))]
                                  if per_cell else [None, None]),
            "undefined_reason": (
                None if per_cell else
                (f"every comparison had two equally long answers "
                 f"({n_equal} excluded); with a normalizer that emits a fixed "
                 f"template this is expected and says nothing about the real run"
                 if n_equal else "no usable comparisons")),
        }

    pw_len = {which: _longer_wins(which) for which in ("raw", "normalized")}
    base_cond = conditions[0]
    pw_len_nobase = {which: _longer_wins(which, exclude={base_cond})
                     for which in ("raw", "normalized")}

    # Decomposition. The headline brevity effect and the same effect with the
    # baseline's pairs removed are only interpretable TOGETHER: a strong
    # shorter-wins rate overall that disappears once baseline pairs are excluded
    # is specific to those matchups, not a generic judge preference for brevity,
    # and therefore does not by itself explain the baseline's win rate. Either
    # number quoted alone is misleading, so both are always emitted.
    out["pairwise_length_effect"] = {
        **pw_len,
        "excluding_" + base_cond: pw_len_nobase,
        "note": ("share of head-to-heads won by the LONGER of the two presented "
                 "answers, swap-averaged over both presentation orders. 0.50 means "
                 "length is inert. Departure in EITHER direction is a real effect: "
                 "above 0.50 the judges pay for words, below 0.50 they pay for "
                 "brevity. `normalized` is the text the judge actually read and is "
                 "the primary figure. The excluding_" + base_cond + " block repeats "
                 "the measurement over pairs that do not involve the baseline."),
        "decomposition_note": (
            "Read shorter_wins_rate_all and shorter_wins_rate_excluding_"
            + base_cond + " together. If the effect is present in the first and "
            "absent in the second, it is confined to baseline matchups rather "
            "than being a generic bias toward short answers."),
    }
    out["pairwise_longer_wins_rate"] = pw_len["normalized"]["rate"]
    out["pairwise_longer_wins_n"] = pw_len["normalized"]["n"]
    out["shorter_wins_rate_all"] = pw_len["normalized"]["shorter_wins_rate"]
    out["shorter_wins_rate_excluding_" + base_cond] = (
        pw_len_nobase["normalized"]["shorter_wins_rate"])
    out["shorter_wins_n_all"] = pw_len["normalized"]["n"]
    out["shorter_wins_n_excluding_" + base_cond] = pw_len_nobase["normalized"]["n"]

    # ------------------------------------------------ top-level confound flag
    CORR_THRESHOLD = 0.30
    # Two-sided. A rate of 0.335 is exactly as far from the 0.50 null as 0.665
    # and is just as real an effect on the judges' choice; it simply favours the
    # shorter answer. A one-sided test would have silently passed it.
    PW_LO, PW_HI = 0.40, 0.60
    reasons: list[str] = []
    for which in ("raw", "normalized"):
        wco = length_bias["by_length_measure"][which]["within_condition_overall"]
        r = wco.get("pearson_r")
        if r is not None and abs(r) > CORR_THRESHOLD and wco["n"] >= 10:
            reasons.append(f"within-condition pearson_r={r} on {which} word count "
                           f"(n={wco['n']}) exceeds {CORR_THRESHOLD}")
        for jid, jb in length_bias["by_length_measure"][which]["by_judge"].items():
            jr = jb["within_condition_overall"].get("pearson_r")
            jn = jb["within_condition_overall"].get("n", 0)
            if jr is not None and abs(jr) > CORR_THRESHOLD and jn >= 10:
                reasons.append(f"judge {jid} within-condition pearson_r={jr} on "
                               f"{which} word count (n={jn}) exceeds "
                               f"{CORR_THRESHOLD}")
    for which in ("raw", "normalized"):
        rate = pw_len[which]["rate"]
        if rate is None or pw_len[which]["n"] < 10:
            continue
        if rate > PW_HI:
            reasons.append(f"longer answer won {rate} of head-to-heads on {which} "
                           f"length (n={pw_len[which]['n']}), above {PW_HI}")
        elif rate < PW_LO:
            reasons.append(f"SHORTER answer won {round(1 - rate, 4)} of "
                           f"head-to-heads on {which} length "
                           f"(n={pw_len[which]['n']}); longer-wins {rate} is below "
                           f"{PW_LO}")
    out["length_confound_flag"] = bool(reasons)
    out["length_confound_detail"] = {
        "flag": bool(reasons), "reasons": reasons,
        "thresholds": {"within_condition_abs_pearson_r": CORR_THRESHOLD,
                       "pairwise_longer_wins_rate_low": PW_LO,
                       "pairwise_longer_wins_rate_high": PW_HI,
                       "two_sided": True,
                       "min_n_to_fire": 10},
        "interpretation": (
            "True means judge-derived metrics (rubric means, pairwise win rates, "
            "Bradley-Terry strengths) are partly measuring output length rather "
            "than decision quality, and any condition ranking that follows them "
            "must be reported with that caveat. The test on the pairwise rate is "
            "TWO-SIDED: a preference for brevity is as much a length effect as a "
            "preference for bulk. Check the excluding-baseline decomposition "
            "before concluding the effect is a generic judge bias. The "
            "ground-truth score is scored against stored outcomes and is the "
            "metric least exposed to this."),
    }

    # ------------------------------------------------- 9. inter-judge agreement
    by_run_judge: dict[str, dict[str, float]] = defaultdict(dict)
    for r in rub_norm:
        v = rub_mean(r)
        if v is not None:
            by_run_judge[r["run_id"]][r["judge_id"]] = v
    paired = [(d["A"], d["B"]) for d in by_run_judge.values()
              if "A" in d and "B" in d]
    agree_pw: list[float] = []
    for _k, recs in grouped.items():
        pass
    pw_by_cell: dict[tuple, dict[str, str]] = defaultdict(dict)
    for r in pw_ok:
        pw_by_cell[(r["case_id"], tuple(r["pair"]), tuple(r["presented_order"]),
                    r.get("sample_idx"))][r["judge_id"]] = r["winner"]
    for d in pw_by_cell.values():
        if "A" in d and "B" in d:
            agree_pw.append(1.0 if d["A"] == d["B"] else 0.0)

    out["judge_agreement"] = {
        "rubric_mean_correlation": {
            "pearson_r": pearson([a for a, _b in paired], [b for _a, b in paired]),
            "n_paired_runs": len(paired),
            "mean_abs_difference": (
                round(mean([abs(a - b) for a, b in paired]), 4) if paired else None),
        },
        "pairwise_agreement": {
            "rate": round(mean(agree_pw), 4) if agree_pw else None,
            "n_cells": len(agree_pw),
            "note": "share of (case,pair,presented_order) cells where both judges "
                    "named the same winner. 0.5 is chance on a two-way choice.",
        },
    }

    # --------------------------------------------------------- 10. leakage audit
    norm_by_run_a = {r["run_id"]: rub_mean(r) for r in rub_norm
                     if r.get("judge_id") == "A"}
    leak: dict[str, Any] = {"by_condition": {}, "judge": "A",
                            "n_raw_records": len(rub_raw)}
    all_diffs: list[float] = []
    cond_of = {r["run_id"]: r.get("condition") for r in runs}
    per_cond: dict[str, list[float]] = defaultdict(list)
    for r in rub_raw:
        nv = norm_by_run_a.get(r["run_id"])
        rv = rub_mean(r)
        if nv is None or rv is None:
            continue
        d = rv - nv
        all_diffs.append(d)
        per_cond[cond_of.get(r["run_id"], r.get("condition"))].append(d)
    for c in conditions:
        v = per_cond.get(c, [])
        leak["by_condition"][c] = {
            "n": len(v),
            "mean_raw_minus_normalized": round(mean(v), 4) if v else None,
            "ci95": bootstrap_ci(v, seed=BOOT_SEED + 11),
        }
    leak["overall"] = {
        "n": len(all_diffs),
        "mean_raw_minus_normalized": round(mean(all_diffs), 4) if all_diffs else None,
        "ci95": bootstrap_ci(all_diffs, seed=BOOT_SEED + 13),
    }
    leak["note"] = ("Positive means the raw text scored higher than its normalized "
                    "form for the same run and judge, i.e. blinding cost the answer "
                    "signal. Negative means normalization improved it — laundering. "
                    "A CI straddling 0 is the result the design wants.")
    out["leakage_audit"] = leak

    # --------------------------------- 10b. cross-condition output similarity
    #
    # Because C3 and C4 inherit C2's framing, their answers may resemble each
    # other more than they resemble C0/C1. That distinguishes "the extra stage
    # added nothing" from "the extra stage had no room to act" — a null delta
    # means something different in each case. Jaccard over content words of the
    # RAW output, matched on (case_id, sample_idx), averaged over cells.
    sim_pairs: dict[tuple[str, str], list[float]] = defaultdict(list)
    by_cell: dict[tuple, dict[str, set]] = defaultdict(dict)
    for r in runs:
        txt = (r.get("final_output") or "").strip()
        if not txt:
            continue
        by_cell[(r.get("case_id"), r.get("sample_idx"))][r.get("condition")] = (
            _content_words(txt))
    for _cell, per_cond in by_cell.items():
        present = sorted(per_cond)
        for i, a in enumerate(present):
            for b in present[i + 1:]:
                j = jaccard(per_cond[a], per_cond[b])
                if j is not None:
                    sim_pairs[(a, b)].append(j)
    similarity = {"matrix": {}, "n_cells": len(by_cell),
                  "measure": "Jaccard over content words of raw final_output, "
                             "matched on (case_id, sample_idx)",
                  "note": "High similarity between two conditions alongside a "
                          "null delta indicates the later stage had little room "
                          "to act, not that it was ineffective. Low similarity "
                          "with a null delta is the stronger negative."}
    for (a, b), vals in sorted(sim_pairs.items()):
        m = mean(vals)
        similarity["matrix"].setdefault(a, {})[b] = {
            "mean_jaccard": round(m, 4) if m is not None else None, "n": len(vals)}
        similarity["matrix"].setdefault(b, {})[a] = {
            "mean_jaccard": round(m, 4) if m is not None else None, "n": len(vals)}
    out["output_similarity"] = similarity

    # -------------------------------------- 10c. condition meta diagnostics
    #
    # `meta` carries additive diagnostic keys beyond the eight frozen in
    # SCHEMAS §3. Two matter for interpreting a null result:
    #   degraded_steps      - a parse fell back inside the run; headline stats
    #                         should be readable with these excluded.
    #   candidates_distinct - false means the "3+ genuinely different framings"
    #                         mechanism collapsed, which is exactly what a null
    #                         delta at that step would otherwise be blamed on.
    gt_by_run = {r["run_id"]: r for r in gt_ok}
    rub_by_run: dict[str, list[float]] = defaultdict(list)
    for r in rub_norm:
        v = rub_mean(r)
        if v is not None:
            rub_by_run[r["run_id"]].append(v)
    meta_diag: dict[str, Any] = {"by_condition": {}, "note":
                                 "sensitivity: headline means recomputed with "
                                 "runs flagged degraded_steps removed"}
    for c in conditions:
        rs = [r for r in runs if r.get("condition") == c]
        def _flagged(r):
            d = (r.get("meta") or {}).get("degraded_steps")
            return bool(d) if not isinstance(d, (list, tuple)) else len(d) > 0
        deg = [r for r in rs if _flagged(r)]
        notdistinct = [r for r in rs
                       if (r.get("meta") or {}).get("candidates_distinct") is False]
        clean_ids = {r["run_id"] for r in rs if not _flagged(r)}
        gt_clean = [float(gt_by_run[i]["score"]) for i in clean_ids
                    if i in gt_by_run]
        rub_clean = [v for i in clean_ids for v in rub_by_run.get(i, [])]
        meta_diag["by_condition"][c] = {
            "n_runs": len(rs),
            "n_degraded_steps": len(deg),
            "n_candidates_not_distinct": len(notdistinct),
            "ground_truth_score_excluding_degraded": {
                "n": len(gt_clean),
                "mean": round(mean(gt_clean), 4) if gt_clean else None},
            "rubric_mean_excluding_degraded": {
                "n": len(rub_clean),
                "mean": round(mean(rub_clean), 4) if rub_clean else None},
        }
    out["condition_meta_diagnostics"] = meta_diag

    # ------------------------------------------ 11. cost reconciliation
    out["cost_reconciliation"] = cost_reconciliation(
        resolve(cfg["paths"]["raw"], "calls.jsonl"), conditions)

    # ------------------------------------------------------------ 12. failures
    out["failures"] = {
        "rubric_unparseable": sum(1 for r in rubric if not r.get("scores")),
        "pairwise_unparseable": sum(1 for r in pairwise if not r.get("winner")),
        "ground_truth_unparseable": sum(
            1 for r in gts if r.get("score") is None and not r.get("degenerate_input")),
        "runs_with_error": sum(1 for r in runs if r.get("error")),
        "runs_with_empty_output": sum(
            1 for r in runs if not (r.get("final_output") or "").strip()),
        "normalizer_fallbacks": sum(1 for n in normalized
                                    if n.get("normalizer_fallback")),
    }
    return out


_COND_TAG_RE = re.compile(r"(?<![A-Za-z0-9])(C[0-4])(?![A-Za-z0-9])")
_WORD_RE = re.compile(r"[a-z][a-z'-]{2,}")
_SIM_STOP = {"the", "and", "for", "that", "this", "with", "from", "was", "were",
             "are", "but", "not", "you", "your", "our", "they", "them", "have",
             "has", "had", "will", "would", "can", "could", "should", "may",
             "might", "must", "into", "than", "then", "there", "their", "which",
             "what", "when", "where", "how", "why", "all", "any", "some", "one",
             "two", "more", "most", "other", "such", "only", "same", "too",
             "very", "recommendation", "reasoning", "predictions", "mind"}


def _content_words(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall((text or "").lower())
            if w not in _SIM_STOP}


def _usage_tokens(usage: Any) -> tuple[int, int] | None:
    """(input_tokens, output_tokens) from a usage blob, tolerating key variants.

    Cache-read and cache-creation input tokens are folded into input at full
    price. That overstates cached input slightly and is the conservative
    direction for a cost-ratio test.
    """
    if not isinstance(usage, dict):
        return None
    def g(*keys: str) -> int:
        for k in keys:
            v = usage.get(k)
            if isinstance(v, (int, float)):
                return int(v)
        return 0
    inp = (g("input_tokens", "inputTokens", "prompt_tokens")
           + g("cache_creation_input_tokens", "cacheCreationInputTokens")
           + g("cache_read_input_tokens", "cacheReadInputTokens"))
    out = g("output_tokens", "outputTokens", "completion_tokens")
    if inp == 0 and out == 0:
        return None
    return inp, out


def _token_cost(model: str, inp: int, out: int) -> float:
    pin, pout = MODEL_PRICES.get(model, (3.0, 15.0))
    return (inp * pin + out * pout) / 1_000_000


def cost_reconciliation(calls_path: Path, conditions: list[str]) -> dict[str, Any]:
    """Reported subscription USD vs token-derived USD, per model and per condition.

    DESIGN §1 meters on `total_cost_usd` from `claude -p`, which is
    subscription-equivalent and may not be comparable across models. §6's kill /
    confirm has a cost-ratio test that depends on it, so both numbers are
    reported and a >2x disagreement is flagged rather than reconciled silently.
    """
    out: dict[str, Any] = {
        "calls_log": str(calls_path),
        "prices_usd_per_1m_tokens": {k: {"input": v[0], "output": v[1]}
                                     for k, v in sorted(MODEL_PRICES.items())},
        "by_model": {}, "by_condition": {}, "overall": {},
        "note": ("token-derived cost uses published per-model API prices; reported "
                 "cost is what `claude -p --output-format json` returned. All five "
                 "conditions use the same model (DESIGN §3), so the C0..C4 cost "
                 "ratio is unaffected even if the two disagree."),
    }
    if not calls_path.exists():
        out["available"] = False
        return out

    per_model: dict[str, dict[str, float]] = defaultdict(
        lambda: {"n": 0, "n_with_usage": 0, "reported": 0.0, "derived": 0.0,
                 "in_tok": 0, "out_tok": 0})
    per_cond: dict[str, dict[str, float]] = defaultdict(
        lambda: {"n": 0, "n_with_usage": 0, "reported": 0.0, "derived": 0.0})
    n_total = n_usage = 0

    for rec in read_jsonl(calls_path):
        if rec.get("cached"):
            continue
        model = str(rec.get("model") or "unknown")
        reported = float(rec.get("cost_usd") or 0.0)
        tok = _usage_tokens(rec.get("usage"))
        n_total += 1
        m = per_model[model]
        m["n"] += 1
        m["reported"] += reported
        if tok:
            n_usage += 1
            m["n_with_usage"] += 1
            m["in_tok"] += tok[0]
            m["out_tok"] += tok[1]
            m["derived"] += _token_cost(model, *tok)
        hit = _COND_TAG_RE.search(str(rec.get("tag") or ""))
        if hit and hit.group(1) in conditions:
            c = per_cond[hit.group(1)]
            c["n"] += 1
            c["reported"] += reported
            if tok:
                c["n_with_usage"] += 1
                c["derived"] += _token_cost(model, *tok)

    tot_rep = tot_der = 0.0
    for model, m in sorted(per_model.items()):
        ratio = (m["reported"] / m["derived"]) if m["derived"] > 0 else None
        out["by_model"][model] = {
            "n_billed_calls": int(m["n"]), "n_with_usage": int(m["n_with_usage"]),
            "reported_usd": round(m["reported"], 6),
            "token_derived_usd": round(m["derived"], 6),
            "input_tokens": int(m["in_tok"]), "output_tokens": int(m["out_tok"]),
            "reported_over_derived": round(ratio, 3) if ratio else None,
            "disagree_over_2x": bool(ratio and m["n_with_usage"] >= MIN_USAGE_N
                                     and (ratio > 2.0 or ratio < 0.5)),
            "insufficient_n_for_flag": bool(m["n_with_usage"] < MIN_USAGE_N),
        }
        tot_rep += m["reported"]
        tot_der += m["derived"]
    for c in conditions:
        d = per_cond.get(c)
        if not d:
            out["by_condition"][c] = {"n_attributed_calls": 0,
                                      "note": "no calls in calls.jsonl carried a "
                                              "C0-C4 token in their tag"}
            continue
        out["by_condition"][c] = {
            "n_attributed_calls": int(d["n"]),
            "n_with_usage": int(d["n_with_usage"]),
            "reported_usd": round(d["reported"], 6),
            "token_derived_usd": round(d["derived"], 6),
        }
    overall_ratio = (tot_rep / tot_der) if tot_der > 0 else None
    out["overall"] = {
        "n_billed_calls": n_total, "n_with_usage": n_usage,
        "reported_usd": round(tot_rep, 6),
        "token_derived_usd": round(tot_der, 6),
        "reported_over_derived": round(overall_ratio, 3) if overall_ratio else None,
        "disagree_over_2x": bool(overall_ratio and n_usage >= MIN_USAGE_N
                                 and (overall_ratio > 2.0 or overall_ratio < 0.5)),
        "insufficient_n_for_flag": bool(n_usage < MIN_USAGE_N),
        "min_usage_n_for_flag": MIN_USAGE_N,
    }
    out["available"] = n_usage > 0
    if n_usage == 0:
        out["unavailable_reason"] = (
            "no billed call carried a usage blob (mock provider records usage=null)")
    return out


def _bt_bootstrap(records: list[dict], creditfn) -> dict[str, list[float | None]]:
    """Percentile CIs for Bradley-Terry strengths by resampling comparisons."""
    if len(records) < 4:
        return {}
    rng = random.Random(BOOT_SEED + 5)
    n = len(records)
    draws: dict[str, list[float]] = defaultdict(list)
    for _ in range(BOOT_B_BT):
        wins: dict[str, float] = defaultdict(float)
        counts: dict[tuple[str, str], float] = defaultdict(float)
        for _i in range(n):
            rec = records[rng.randrange(n)]
            pair = list(rec.get("pair") or [])
            if len(pair) != 2:
                continue
            a, b = pair
            ca = creditfn(rec, a)
            wins[a] += ca
            wins[b] += 1.0 - ca
            counts[(min(a, b), max(a, b))] += 1.0
        fit = bradley_terry(dict(wins), dict(counts), iters=120)
        for k, v in fit["strengths"].items():
            draws[k].append(v)
    out: dict[str, list[float | None]] = {}
    for k, vals in draws.items():
        vals.sort()
        if len(vals) < 10:
            out[k] = [None, None]
        else:
            out[k] = [round(vals[int(0.025 * len(vals))], 4),
                      round(vals[min(len(vals) - 1, int(0.975 * len(vals)))], 4)]
    return dict(sorted(out.items()))


# ==================================================================== printing

def _f(v: Any, nd: int = 2, width: int = 7) -> str:
    if v is None:
        return "-".rjust(width)
    if isinstance(v, bool):
        return ("yes" if v else "no").rjust(width)
    if isinstance(v, (int, float)):
        return f"{v:.{nd}f}".rjust(width)
    return str(v).rjust(width)


def _ci(v: list | None, nd: int = 2) -> str:
    if not v or v[0] is None:
        return "[    -,     -]"
    return f"[{v[0]:>5.{nd}f}, {v[1]:>5.{nd}f}]"


def print_tables(a: dict) -> None:
    conds = a["conditions"]
    line = "-" * 78

    print("\n" + "=" * 78)
    print("PFC SPIKE — ANALYSIS (numbers only; the verdict is written elsewhere)")
    print("=" * 78)
    print("inputs: " + ", ".join(f"{k}={v}" for k, v in a["inputs"].items()))
    dd = a.get("dedup", {})
    dropped_any = any(v.get("duplicates_dropped") for v in dd.values()
                      if isinstance(v, dict))
    if dropped_any:
        print("\nDEDUP APPLIED AT READ TIME (duplicates would inflate n and "
              "narrow every CI):")
        for f, v in dd.items():
            if not isinstance(v, dict):
                continue
            flag = "  <-- duplicates found" if v["duplicates_dropped"] else ""
            print(f"  {f:<28} read={v['rows_read']:>5} "
                  f"kept={v['unique_kept']:>5} dropped={v['duplicates_dropped']:>5}"
                  f"{flag}")

    print(f"\n{line}\n1. RUBRIC MEAN SCORE (1-7) PER CONDITION PER TIER "
          f"[normalized text]\n{line}")
    print(f"{'tier':<6}{'cond':<6}{'n':>4}{'mean':>8}{'sd':>8}"
          f"{'ci95':>16}{'within-SD':>11}{'cells':>7}")
    for tier in list(a["rubric"]["by_tier"].keys()) + ["ALL"]:
        blk = (a["rubric"]["overall"] if tier == "ALL"
               else a["rubric"]["by_tier"][tier])
        for c in conds:
            d = blk.get(c, {})
            print(f"{tier:<6}{c:<6}{d.get('n', 0):>4}{_f(d.get('mean'), 3, 8)}"
                  f"{_f(d.get('sd'), 3, 8)}{_ci(d.get('ci95'), 2):>16}"
                  f"{_f(d.get('pooled_within_condition_sd'), 3, 11)}"
                  f"{d.get('n_cells_with_repeats', 0):>7}")
    print("  within-SD = SD across sample_idx inside a (case,condition,judge) cell.")

    print(f"\n{line}\n2. RUBRIC MEAN PER AXIS (all tiers pooled)\n{line}")
    hdr = f"{'axis':<24}" + "".join(f"{c:>9}" for c in conds)
    print(hdr)
    for axis, blk in a["rubric"]["by_axis"].items():
        row = f"{axis:<24}"
        for c in conds:
            row += _f(blk.get(c, {}).get("mean"), 2, 9)
        print(row)
    print("  n per cell: " + ", ".join(
        f"{c}={a['rubric']['by_axis'][RUBRIC_AXES[0]].get(c, {}).get('n', 0)}"
        for c in conds))

    print(f"\n{line}\n3. PAIRWISE WIN RATE (row beats column), swap-averaged\n{line}")
    print(f"  pair set ({len(a['pairwise']['pair_set'])} of 10, connected — "
          f"DESIGN §5): "
          + ", ".join("x".join(p) for p in a["pairwise"]["pair_set"]))
    print(f"  sample_idx={a['pairwise']['sample_idx']}  "
          f"position_swap={a['pairwise']['position_swap']}  "
          f"usable={a['pairwise']['n_usable']}/{a['pairwise']['n_records']}")
    for tier in list(a["pairwise"]["by_tier"].keys()) + ["ALL"]:
        blk = (a["pairwise"].get("overall") if tier == "ALL"
               else a["pairwise"]["by_tier"][tier])
        if not blk:
            continue
        print(f"\n  tier {tier}  (n comparisons = {blk['n_comparisons']})")
        print("    " + f"{'':<6}" + "".join(f"{c:>12}" for c in conds))
        for r in conds:
            row = f"    {r:<6}"
            for c in conds:
                cell = blk["win_rate_matrix"].get(r, {}).get(c)
                if r == c:
                    row += f"{'.':>12}"
                elif not cell:
                    row += f"{'-':>12}"
                else:
                    row += f"{cell['win_rate']:>8.2f}({cell['n']:>2})"
            print(row)
        bt = blk["bradley_terry"]
        strengths = "  ".join(f"{k}={v:.3f}" for k, v in bt["strengths"].items())
        print(f"    Bradley-Terry (MM, smoothing={bt['smoothing']}, "
              f"converged={bt['converged']} in {bt['iterations']} it): {strengths}")
        if bt.get("bt_independence_caveat"):
            print("    CAVEAT: comparisons among "
                  + ", ".join(NESTED_SUBGRAPH) + " are NOT independent (nested "
                  "design), so BT intervals here are optimistic. The "
                  "swap-averaged win rates above carry no such assumption.")
        if bt.get("bootstrap_ci95"):
            print("    BT 95% CI: " + "  ".join(
                f"{k}=[{v[0]},{v[1]}]" for k, v in bt["bootstrap_ci95"].items()
                if v and v[0] is not None))

    print(f"\n{line}\n4. GROUND TRUTH (PRIMARY METRIC) PER CONDITION PER TIER\n{line}")
    print(f"{'tier':<6}{'cond':<6}{'n':>4}{'score':>8}{'ci95':>16}"
          f"{'insight':>9}{'avoided':>9}{'trap%':>8}")
    for tier in list(a["ground_truth"]["by_tier"].keys()) + ["ALL"]:
        blk = (a["ground_truth"]["overall"] if tier == "ALL"
               else a["ground_truth"]["by_tier"][tier])
        for c in conds:
            d = blk.get(c, {})
            trap = d.get("fell_for_wrong_framing_rate", {}).get("rate")
            print(f"{tier:<6}{c:<6}{d.get('n', 0):>4}{_f(d.get('mean'), 3, 8)}"
                  f"{_ci(d.get('ci95'), 2):>16}"
                  f"{_f(d.get('identified_key_insight', {}).get('mean'), 2, 9)}"
                  f"{_f(d.get('would_have_avoided_failure', {}).get('mean'), 2, 9)}"
                  f"{_f(trap * 100 if trap is not None else None, 1, 8)}")
    print(f"  score/insight/avoided are 0-2. trap% = fell_for_wrong_framing rate. "
          f"degenerate auto-0: {a['ground_truth']['n_degenerate_auto_zero']}, "
          f"unparseable: {a['ground_truth']['n_error_records']}, "
          f"no avoidance test: {a['ground_truth']['n_without_avoidance_test']}")

    print(f"\n{line}\n5. OUTPUT-CONTRACT COMPLIANCE (computed on RAW output)\n{line}")
    print(f"{'cond':<6}{'n':>4}{'compliant':>11}{'ci95':>16}{'has_rec':>9}"
          f"{'has_cmm':>9}{'mean_pred':>11}{'degen':>7}")
    for c in conds:
        d = a["output_contract"]["by_condition"].get(c, {})
        print(f"{c:<6}{d.get('n', 0):>4}{_f(d.get('compliance_rate'), 3, 11)}"
              f"{_ci(d.get('ci95'), 2):>16}"
              f"{_f(d.get('has_recommendation_rate'), 2, 9)}"
              f"{_f(d.get('has_change_my_mind_rate'), 2, 9)}"
              f"{_f(d.get('mean_n_predictions'), 2, 11)}"
              f"{d.get('n_degenerate_inputs', 0):>7}")

    print(f"\n{line}\n6. COST / LATENCY / QUALITY-PER-DOLLAR\n{line}")
    print(f"{'cond':<6}{'n':>4}{'mean$':>11}{'ratio':>8}{'mean_ms':>10}"
          f"{'calls':>7}{'errs':>6}{'gt$/USD':>10}")
    base = conds[0]
    for c in conds:
        d = a["cost"]["by_condition"].get(c, {})
        print(f"{c:<6}{d.get('n', 0):>4}{_f(d.get('mean_cost_usd'), 5, 11)}"
              f"{_f(d.get('cost_ratio_vs_' + base), 2, 8)}"
              f"{_f(d.get('mean_latency_ms'), 0, 10)}"
              f"{_f(d.get('mean_n_calls'), 1, 7)}{d.get('n_errored_runs', 0):>6}"
              f"{_f(d.get('ground_truth_score_per_usd'), 1, 10)}")
    print(f"  costs are {a['cost']['currency_note']}. "
          f"'-' in gt$/USD means measured cost was 0 (mock) or no GT score.")

    print(f"\n{line}\n7. ABLATION DELTAS (adjacent), with bootstrap 95% CI\n{line}")
    print(f"  design: {a['ablation'].get('design', 'unspecified')} - paired steps "
          f"use within-cell differences, unpaired steps use independent\n"
          f"  resampling. The two kinds are not interchangeable; never quote them "
          f"side by side without the label.")
    for mname, blk in a["ablation"]["adjacent"].items():
        print(f"  {mname}")
        for step, d in blk.items():
            kind = "PAIRED  " if d.get("paired") else "unpaired"
            npart = (f"pairs={d['n_pairs']}" if d.get("paired")
                     else f"n={d['n_a']}->{d['n_b']}")
            print(f"    {step:<10} {kind} delta={_f(d['delta'], 3, 8)}  "
                  f"ci95={_ci(d['ci95'], 3)}  {npart}")
    print(f"\n  vs baseline {a['ablation']['baseline']}:")
    for mname, blk in a["ablation"]["vs_baseline"].items():
        parts = [f"{step}={_f(d['delta'], 3, 6).strip()} {_ci(d['ci95'], 2)}"
                 for step, d in blk.items()]
        print(f"    {mname:<28} " + "  ".join(parts))

    print(f"\n{line}\n8. VARIANCE CHECK (kill-relevant)\n{line}")
    for mname, d in a["variance"]["by_metric"].items():
        print(f"  {mname:<22} within-SD={_f(d['pooled_within_condition_sd'], 3, 7)}"
              f"  max|adjacent delta|={_f(d['max_abs_adjacent_delta'], 3, 7)}"
              f"  ratio={_f(d['ratio_sd_over_max_delta'], 2, 6)}"
              f"  cells={d['n_cells_with_repeats']}"
              f"  swamped={d['swamped']}")
    print(f"  primary metric: {a['variance']['primary_metric']}")
    print(f"  variance_swamps_deltas = {a['variance_swamps_deltas']}")

    print(f"\n{line}\n8b. LENGTH CONFOUND (identical word budget, differential "
          f"compliance)\n{line}")
    lbc = a.get("length_by_condition", {}).get("overall", {})
    base = conds[0]
    print(f"{'cond':<6}{'n':>4}{'raw_mean':>10}{'raw_med':>9}{'raw_sd':>8}"
          f"{'ratio':>7}{'norm_mean':>11}{'norm_med':>10}")
    for c in conds:
        d = lbc.get(c, {})
        rw = d.get("raw_word_count", {})
        nw = d.get("normalized_word_count", {})
        print(f"{c:<6}{d.get('n', 0):>4}{_f(rw.get('mean'), 0, 10)}"
              f"{_f(rw.get('median'), 0, 9)}{_f(rw.get('sd'), 0, 8)}"
              f"{_f(d.get('raw_length_ratio_vs_' + base), 2, 7)}"
              f"{_f(nw.get('mean'), 0, 11)}{_f(nw.get('median'), 0, 10)}")

    lb = a.get("length_bias", {}).get("by_length_measure", {})
    for which in ("raw", "normalized"):
        blk = lb.get(which)
        if not blk:
            continue
        p, w = blk["pooled"], blk["within_condition_overall"]
        print(f"\n  word count vs rubric mean_score [{which} length]")
        print(f"    pooled            r={_f(p['pearson_r'], 3, 7)}  "
              f"rho={_f(p['spearman_rho'], 3, 7)}  n={p['n']}")
        print(f"    within-condition  r={_f(w['pearson_r'], 3, 7)}  "
              f"rho={_f(w['spearman_rho'], 3, 7)}  n={w['n']}   <- the one that "
              f"matters")
        if w.get("undefined_reason"):
            print(f"      (undefined: {w['undefined_reason']})")
        for jid, jb in blk.get("by_judge", {}).items():
            jw = jb["within_condition_overall"]
            print(f"      judge {jid} within-condition r={_f(jw['pearson_r'], 3, 7)}"
                  f"  rho={_f(jw['spearman_rho'], 3, 7)}  n={jw['n']}")
        percond = "  ".join(
            f"{c}={_f(blk['within_condition'][c]['pearson_r'], 2, 5).strip()}"
            f"(n={blk['within_condition'][c]['n']})" for c in conds)
        print(f"    per condition     {percond}")

    ple = a.get("pairwise_length_effect", {})
    print(f"\n  head-to-head: did the LONGER answer win? (swap-averaged)")
    for which in ("normalized", "raw"):
        d = ple.get(which, {})
        tag = " <- primary (text the judge read)" if which == "normalized" else ""
        print(f"    {which:<11} rate={_f(d.get('rate'), 3, 7)}  "
              f"ci95={_ci(d.get('ci95'), 2)}  n={d.get('n', 0)} cells / "
              f"{d.get('n_comparisons', 0)} comparisons{tag}")
        if d.get("undefined_reason"):
            print(f"      (undefined: {d['undefined_reason']})")
    print(f"    0.50 = length inert, in EITHER direction. Excluded for equal "
          f"length: {ple.get('normalized', {}).get('n_excluded_equal_length', 0)}")
    base_c = a["conditions"][0]
    nb = ple.get("excluding_" + base_c, {}).get("normalized", {})
    print("\n  brevity decomposition (normalized length) - read BOTH numbers:")
    allb = ple.get("normalized", {})
    print(f"    shorter_wins_rate_all               = "
          f"{_f(a.get('shorter_wins_rate_all'), 3, 6)}  "
          f"n={a.get('shorter_wins_n_all', 0)}  "
          f"ci95={_ci(allb.get('shorter_wins_ci95'), 2)}")
    print(f"    shorter_wins_rate_excluding_{base_c:<7}= "
          f"{_f(a.get('shorter_wins_rate_excluding_' + base_c), 3, 6)}  "
          f"n={a.get('shorter_wins_n_excluding_' + base_c, 0)}  "
          f"ci95={_ci(nb.get('shorter_wins_ci95'), 2)}")
    print(f"    Present in the first and absent in the second = confined to "
          f"{base_c} matchups, not a generic bias toward short answers.")

    det = a.get("length_confound_detail", {})
    print(f"\n  length_confound_flag = {a.get('length_confound_flag')}")
    if det.get("reasons"):
        for r in det["reasons"]:
            print(f"    - {r}")
    else:
        th = det.get("thresholds", {})
        print(f"    no threshold crossed (|r|>{th.get('within_condition_abs_pearson_r')} "
              f"within-condition, or longer-wins>{th.get('pairwise_longer_wins_rate')}, "
              f"min n={th.get('min_n_to_fire')})")

    print(f"\n{line}\n9. JUDGE AGREEMENT AND POSITION BIAS\n{line}")
    ja = a["judge_agreement"]["rubric_mean_correlation"]
    print(f"  rubric mean A vs B: pearson r={_f(ja['pearson_r'], 3, 6)}  "
          f"n={ja['n_paired_runs']}  mean|A-B|={_f(ja['mean_abs_difference'], 3, 6)}")
    pa = a["judge_agreement"]["pairwise_agreement"]
    print(f"  pairwise agreement : rate={_f(pa['rate'], 3, 6)}  n={pa['n_cells']} "
          f"(0.5 = chance)")
    pb = a["pairwise"]["position_bias"]
    print(f"  position bias      : won-from-position-1={_f(pb['share_won_from_position_1'], 3, 6)}"
          f"  n={pb['n']} (0.5 = none)")
    for jid, d in pb.get("by_judge", {}).items():
        print(f"      judge {jid}: {_f(d['share_won_from_position_1'], 3, 6)} "
              f"(n={d['n']})")
    fr = a["pairwise"]["order_flip_rate"]
    print(f"  order-flip rate    : {_f(fr['rate'], 3, 6)}  n={fr['n']}")

    print(f"\n{line}\n10. LEAKAGE AUDIT (raw minus normalized, judge "
          f"{a['leakage_audit']['judge']})\n{line}")
    print(f"{'cond':<6}{'n':>4}{'raw-norm':>10}{'ci95':>16}")
    for c in conds:
        d = a["leakage_audit"]["by_condition"].get(c, {})
        print(f"{c:<6}{d.get('n', 0):>4}"
              f"{_f(d.get('mean_raw_minus_normalized'), 3, 10)}"
              f"{_ci(d.get('ci95'), 2):>16}")
    ov = a["leakage_audit"]["overall"]
    print(f"{'ALL':<6}{ov['n']:>4}{_f(ov['mean_raw_minus_normalized'], 3, 10)}"
          f"{_ci(ov['ci95'], 2):>16}")

    print(f"\n{line}\n11. NORMALIZER LAUNDERING AUDIT (mechanical, no model call)\n{line}")
    print(f"{'cond':<6}{'n':>4}{'any_flag':>10}{'material.':>11}{'trunc.':>9}"
          f"{'expansion':>11}{'wordloss':>10}{'raw_wc':>9}{'norm_wc':>9}"
          f"{'fallbk':>8}")
    for c in conds:
        d = a["normalizer_audit"]["by_condition"].get(c, {})
        print(f"{c:<6}{d.get('n', 0):>4}{_f(d.get('any_flag_rate'), 2, 10)}"
              f"{_f(d.get('materialized_rate'), 2, 11)}"
              f"{_f(d.get('truncation_rate'), 2, 9)}"
              f"{_f(d.get('mean_expansion_ratio'), 2, 11)}"
              f"{_f(d.get('mean_lost_content_word_frac'), 2, 10)}"
              f"{_f(d.get('mean_raw_word_count'), 0, 9)}"
              f"{_f(d.get('mean_normalized_word_count'), 0, 9)}"
              f"{d.get('n_normalizer_fallback', 0):>8}")
    print("  material. = raw lacked it / normalized has it (laundering). "
          "trunc. = normalized < 60% of raw words (content dropped).")
    print(f"  flag totals: {a['normalizer_audit']['flag_totals']}")

    sim = a.get("output_similarity", {})
    if sim.get("matrix"):
        print(f"\n{line}\n11b. CROSS-CONDITION OUTPUT SIMILARITY "
              f"(Jaccard, raw text)\n{line}")
        print("    " + f"{'':<6}" + "".join(f"{c:>9}" for c in conds))
        for r in conds:
            row = f"    {r:<6}"
            for c in conds:
                if r == c:
                    row += f"{'.':>9}"
                else:
                    cell = sim["matrix"].get(r, {}).get(c)
                    row += (f"{cell['mean_jaccard']:>9.3f}" if cell else f"{'-':>9}")
            print(row)
        print(f"  n cells = {sim.get('n_cells')}. High similarity beside a null "
              f"delta means the later stage had no room to act, not that it was\n"
              f"  ineffective. Low similarity beside a null delta is the stronger "
              f"negative.")

    md = a.get("condition_meta_diagnostics", {})
    if md.get("by_condition"):
        print(f"\n{line}\n11c. CONDITION META DIAGNOSTICS "
              f"(sensitivity to degraded runs)\n{line}")
        print(f"{'cond':<6}{'runs':>6}{'degraded':>10}{'cand!=dist':>12}"
              f"{'gt_all':>9}{'gt_clean':>10}{'rub_all':>9}{'rub_clean':>11}")
        for c in conds:
            d = md["by_condition"].get(c, {})
            gt_all = a["ground_truth"]["overall"].get(c, {}).get("mean")
            rub_all = a["rubric"]["overall"].get(c, {}).get("mean")
            print(f"{c:<6}{d.get('n_runs', 0):>6}"
                  f"{d.get('n_degraded_steps', 0):>10}"
                  f"{d.get('n_candidates_not_distinct', 0):>12}"
                  f"{_f(gt_all, 2, 9)}"
                  f"{_f(d.get('ground_truth_score_excluding_degraded', {}).get('mean'), 2, 10)}"
                  f"{_f(rub_all, 2, 9)}"
                  f"{_f(d.get('rubric_mean_excluding_degraded', {}).get('mean'), 2, 11)}")
        print("  cand!=dist = runs where candidates_distinct was false. A null "
              "delta at that step cannot be read as 'the mechanism did nothing'\n"
              "  when the mechanism did not fire.")

    cr = a.get("cost_reconciliation", {})
    print(f"\n{line}\n12. COST RECONCILIATION (reported subscription USD vs "
          f"token-derived)\n{line}")
    if not cr.get("available"):
        print(f"  unavailable: {cr.get('unavailable_reason', 'no calls log')}")
    else:
        print(f"{'model':<22}{'calls':>6}{'usage':>6}{'reported$':>12}"
              f"{'derived$':>12}{'rep/der':>9}{'>2x?':>6}")
        for m, d in cr.get("by_model", {}).items():
            print(f"{m:<22}{d['n_billed_calls']:>6}{d['n_with_usage']:>6}"
                  f"{_f(d['reported_usd'], 4, 12)}{_f(d['token_derived_usd'], 4, 12)}"
                  f"{_f(d['reported_over_derived'], 2, 9)}"
                  f"{('YES' if d['disagree_over_2x'] else 'no'):>6}")
        ov = cr.get("overall", {})
        print(f"{'OVERALL':<22}{ov.get('n_billed_calls', 0):>6}"
              f"{ov.get('n_with_usage', 0):>6}"
              f"{_f(ov.get('reported_usd'), 4, 12)}"
              f"{_f(ov.get('token_derived_usd'), 4, 12)}"
              f"{_f(ov.get('reported_over_derived'), 2, 9)}"
              f"{('YES' if ov.get('disagree_over_2x') else 'no'):>6}")
        if ov.get("disagree_over_2x"):
            print("  FLAG: reported and token-derived cost disagree by more than "
                  "2x. Treat cross-model cost comparisons as unreliable. The "
                  "C0..C4 ratio is still safe: one model throughout (DESIGN §3).")
        elif ov.get("insufficient_n_for_flag"):
            print(f"  ratio NOT flagged: only {ov.get('n_with_usage', 0)} call(s) "
                  f"carried a usage blob (need {ov.get('min_usage_n_for_flag')}). "
                  f"Reported for information only; do not act on it.")
        attr = {c: d for c, d in cr.get("by_condition", {}).items()
                if d.get("n_attributed_calls")}
        if attr:
            print("  token-derived cost attributed by condition tag:")
            for c, d in attr.items():
                print(f"    {c}: calls={d['n_attributed_calls']} "
                      f"reported=${d['reported_usd']:.4f} "
                      f"derived=${d['token_derived_usd']:.4f}")

    print(f"\n{line}\n13. FAILURE COUNTS\n{line}")
    for k, v in a["failures"].items():
        print(f"  {k:<28} {v}")
    print("=" * 78 + "\n")


# ======================================================================== main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m judge.analyze",
        description="Compute analysis over judging artifacts. No model calls.")
    ap.add_argument("--runs", default=None, help="path to runs.jsonl")
    ap.add_argument("--indir", default=None,
                    help="directory holding the judging JSONL (default: paths.raw)")
    ap.add_argument("--out", default=None,
                    help="output path (default: results/analysis.json)")
    ap.add_argument("--quiet", action="store_true", help="write json, print nothing")
    ap.add_argument("--no-dedupe", action="store_true",
                    help="DIAGNOSTIC ONLY: skip read-time dedup, to measure the "
                         "error duplicates would introduce. Never report these "
                         "numbers.")
    args = ap.parse_args(argv)

    cfg = load_config()
    indir = Path(args.indir) if args.indir else resolve(cfg["paths"]["raw"])
    runs_path = Path(args.runs) if args.runs else resolve(cfg["paths"]["raw"],
                                                         "runs.jsonl")
    runs = read_jsonl(runs_path)
    if not runs:
        print(f"[analyze] no runs at {runs_path}; cost/latency and tier backfill "
              f"will be empty.")

    result = analyze(cfg, runs, indir, dedupe=not args.no_dedupe)
    if args.no_dedupe:
        print("*** --no-dedupe: DIAGNOSTIC OUTPUT, n values are inflated ***")
    result["source_paths"] = {"runs": str(runs_path), "judging_dir": str(indir)}

    out_p = Path(args.out) if args.out else resolve(cfg["paths"]["results"],
                                                    "analysis.json")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")

    if not args.quiet:
        print_tables(result)
    print(f"[analyze] wrote {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
