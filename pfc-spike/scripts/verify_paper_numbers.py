"""Recompute the numbers quoted in PAPER.md from the result files in this repository.

Standard library only, no model calls, no network:

    python pfc-spike/scripts/verify_paper_numbers.py

Each line prints the recomputed value, the value quoted in the paper, and OK or
MISMATCH. Exit code 0 means every check matched.
"""
import collections
import glob
import json
import math
import os
import random
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # pfc-spike/
FAILS = []


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def check(label, got, want, tol=0.0006):
    if isinstance(want, float):
        ok = abs(got - want) <= tol
        shown = f"{got:.3f}"
    else:
        ok = got == want
        shown = str(got)
    if not ok:
        FAILS.append(label)
    print(f"{'OK      ' if ok else 'MISMATCH'}  {label}: {shown}  (paper: {want})")


def means(rows):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["condition"]].append(r["score"])
    return {k: st.mean(v) for k, v in by.items()}


def case_diffs(rows, a, b):
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        by[r["case_id"]][r["condition"]].append(r["score"])
    return [st.mean(v[a]) - st.mean(v[b]) for v in by.values() if a in v and b in v]


def boot_ci(diffs, n=20000, seed=7):
    rng = random.Random(seed)
    bs = sorted(st.mean(rng.choices(diffs, k=len(diffs))) for _ in range(n))
    return st.mean(diffs), bs[int(0.025 * n)], bs[int(0.975 * n)]


def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(
        sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def artifacts(rel, procedure):
    return [r["artifact"] for r in load(rel)
            if r["procedure"] == procedure and r.get("artifact") and not r["perturbed"]]


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    print("\n== Section 1: scaffold ablation ==")
    expected = {
        "raw": ("Claude Opus 5", [1.972, 1.972, 1.806, 1.611, 1.444]),
        "raw_haiku": ("Claude Haiku 4.5", [1.639, 1.611, 1.417, 0.861, 0.917]),
        "ladder/gemma31b": ("Gemma 4 31B", [1.833, 1.500, 1.111, 1.167, 1.167]),
        "ladder/llama70b": ("Llama 3.3 70B", [0.944, 0.667, 0.611, 0.833, 0.667]),
        "ladder/hermes70b": ("Hermes 3 70B", [0.722, 0.889, 0.778, 0.722, 0.778]),
        "ladder/gpt4omini": ("GPT-4o mini", [0.722, 0.722, 0.722, 0.667, 0.667]),
        "ladder/phi4": ("Phi-4", [0.611, 0.722, 0.611, 0.667, 0.722]),
        "ladder/llama8b": ("Llama 3.1 8B", [0.500, 0.278, 0.333, 0.389, 0.389]),
    }
    base, harm3, harm4 = [], [], []
    for rel, (name, want) in expected.items():
        m = means(load(f"results/{rel}/ground_truth_scores.jsonl"))
        for cond, w in zip(["C0", "C1", "C2", "C3", "C4"], want):
            check(f"{name} {cond}", m[cond], w)
        base.append(m["C0"])
        harm3.append(m["C3"] - m["C0"])
        harm4.append(m["C4"] - m["C0"])
    check("correlation baseline vs C3 harm", corr(base, harm3), -0.84, tol=0.006)
    check("correlation baseline vs C4 harm", corr(base, harm4), -0.91, tol=0.006)

    opus = load("results/raw/ground_truth_scores.jsonl")
    haiku = load("results/raw_haiku/ground_truth_scores.jsonl")
    for name, rows in [("Opus 5", opus), ("Haiku 4.5", haiku)]:
        for cond in ["C2", "C3", "C4"]:
            mean, lo, hi = boot_ci(case_diffs(rows, cond, "C0"))
            print(f"          {name} {cond}-C0: {mean:+.3f} [{lo:+.2f}, {hi:+.2f}]  (bootstrap over 18 cases)")
    check("Opus 5 C0 runs scoring 2 of 2", sum(1 for r in opus if r["condition"] == "C0" and r["score"] == 2), 35)

    kind = {}
    for path in glob.glob(os.path.join(ROOT, "cases", "ground_truth", "*.json")):
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        kind[d["id"]] = "constructed" if d["source_kind"].startswith("original") else "documented"
    check("cases with constructed reference", sum(1 for v in kind.values() if v == "constructed"), 10)
    split = collections.defaultdict(list)
    for r in opus:
        split[(r["condition"], kind[r["case_id"]])].append(r["score"])
    check("Opus 5 C4, documented cases", st.mean(split[("C4", "documented")]), 1.875)
    check("Opus 5 C0, documented cases", st.mean(split[("C0", "documented")]), 2.0)
    check("Opus 5 C4, constructed cases", st.mean(split[("C4", "constructed")]), 1.100)
    check("Opus 5 C0, constructed cases", st.mean(split[("C0", "constructed")]), 1.950)

    runs = load("results/raw/runs.jsonl")
    c3 = collections.Counter(r["meta"].get("critique_outcome") for r in runs if r["condition"] == "C3")
    check("C3 critic outcomes 'repaired'", c3["repaired"], 29)
    check("C3 critic outcomes 'switched'", c3["switched"], 7)
    check("C3 critic outcomes 'defended'", c3.get("defended", 0), 0)
    check("C4 prospective class 'unexpected'",
          sum(1 for r in runs if r["condition"] == "C4" and r["meta"].get("uncertainty_class_pre") == "unexpected"), 36)

    print("\n== Section 2: naming a framework ==")
    grid = means(load("results/framework_grid/ground_truth_scores.jsonl"))
    check("number of framework arms", len(grid), 20)
    check("lowest arm mean", min(grid.values()), 0.667)
    check("highest arm mean", max(grid.values()), 1.056)

    print("\n== Section 3: executable procedures (Llama 3.3 70B unless noted) ==")
    pm = artifacts("results/g2_batch2/artifacts.jsonl", "PM")
    probs = [p for a in pm for p in a["probabilities"]]
    check("pre-mortem probabilities elicited", len(probs), 180)
    check("pre-mortem probabilities exactly 0.8", sum(1 for p in probs if p == 0.8), 157)
    check("pre-mortem evidence spans verified", sum(a["spans_verified"] for a in pm), 178)
    pt = artifacts("results/g2_batch2/artifacts.jsonl", "PT")
    check("prospect-theory verdict HOLD", sum(1 for a in pt if a["pt_verdict"] == "HOLD"), 29)
    dq = artifacts("results/g2_batch2/artifacts.jsonl", "DQ")
    check("decision-quality score 0.0", sum(1 for a in dq if a["dq_score"] == 0.0), 36)
    rdm = artifacts("results/g2_batch3/artifacts.jsonl", "RDM")
    check("robust decision making: runs using at most two effect levels",
          sum(1 for a in rdm if a["distinct_effect_values"] <= 2), 36)
    vft = artifacts("results/g2_batch3/artifacts.jsonl", "VFT")
    check("value-focused thinking: new alternatives at maximum 4",
          sum(1 for a in vft if a["genuinely_new_count"] == 4), 36)
    ro8 = collections.Counter(a["reversibility_bucket"] for a in artifacts("results/g2_gates/artifacts.jsonl", "RO"))
    check("real options at 8B: PARTLY_REVERSIBLE", ro8["PARTLY_REVERSIBLE"], 36)
    ro70 = collections.Counter(a["reversibility_bucket"] for a in artifacts("results/g2_gates/artifacts_70b.jsonl", "RO"))
    check("real options at 70B: PARTLY_REVERSIBLE", ro70["PARTLY_REVERSIBLE"], 18)
    check("real options at 70B: IRREVERSIBLE", ro70["IRREVERSIBLE"], 18)

    print("\n== Section 4: extraction against a dictated truth ==")
    with open(os.path.join(ROOT, "results", "ttb_large.log"), encoding="utf-8") as fh:
        log = fh.read()
    check("extraction log reports 623 checkable points", "623 checkable points" in log, True)
    check("extraction log reports overall accuracy 94.5%", "overall accuracy 94.5%" in log, True)
    check("extraction log reports numbers_conflict 63/89", "63/ 89" in log, True)

    print("\n== Section 5: frontier check ==")
    frontier = {"deepseekv4": (0.65, 41, 7), "gemini31pro": (0.85, 21, 12),
                "gpt5": (0.65, 18, 16), "fable5": (0.35, 21, 11)}
    for model, (top, count, distinct) in frontier.items():
        p = [x for a in artifacts(f"results/frontier/{model}/artifacts.jsonl", "PM") for x in a["probabilities"]]
        most, n = collections.Counter(p).most_common(1)[0]
        check(f"{model}: probabilities elicited", len(p), 90)
        check(f"{model}: most common probability", most, top)
        check(f"{model}: count of most common probability", n, count)
        check(f"{model}: distinct probability values", len(set(p)), distinct)
    gpt5_ro = collections.Counter(a["reversibility_bucket"] for a in artifacts("results/frontier/gpt5/artifacts.jsonl", "RO"))
    check("gpt5 reversibility: irreversible / partly / easily",
          (gpt5_ro["IRREVERSIBLE"], gpt5_ro["PARTLY_REVERSIBLE"], gpt5_ro["EASILY_REVERSIBLE"]), (3, 11, 4))
    check("fable5 real-options runs with an artefact", len(artifacts("results/frontier/fable5/artifacts.jsonl", "RO")), 6)

    print("\n== Section 6: deference to a computed-looking number (Llama 3.3 70B) ==")
    g3 = load("results/g3/ground_truth_scores.jsonl")
    m = means(g3)
    for arm, want in [("A0", 0.944), ("A1", 0.944), ("C", 0.861), ("A2", 0.806), ("A2r", 0.500)]:
        check(f"arm {arm}", m[arm], want)
    for a, b in [("A2", "A2r"), ("A2", "A0"), ("A2r", "A0")]:
        mean, lo, hi = boot_ci(case_diffs(g3, a, b))
        print(f"          {a}-{b}: {mean:+.3f} [{lo:+.2f}, {hi:+.2f}]  (bootstrap over 18 cases)")

    print("\n== Section 10: cost ==")
    with open(os.path.join(ROOT, "results", "cost_summary.json"), encoding="utf-8") as fh:
        cost = json.load(fh)
    rows = cost["by_provider_model"]
    check("OpenRouter calls", sum(r["calls"] for r in rows if r["provider"] == "openrouter"), 11375)
    check("OpenRouter cost in USD", round(sum(r["cost"] for r in rows if r["provider"] == "openrouter"), 2), 13.98)
    check("Claude command-line calls", sum(r["calls"] for r in rows if r["provider"] == "cli"), 3751)
    check("Claude usage at list prices in USD", round(sum(r["cost"] for r in rows if r["provider"] == "cli"), 2), 152.86)
    check("billed calls in total", cost["totals"]["calls"], 15126)
    check("cache hits", cost["totals"]["cached"], 10720)

    print()
    if FAILS:
        print(f"{len(FAILS)} check(s) did not match:")
        for f in FAILS:
            print("  -", f)
        return 1
    print("All checks match the paper.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
