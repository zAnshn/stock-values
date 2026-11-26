"""Fit the TTB cue table and validities. This is the step that makes TTB different from
the five procedures that died: the numbers below come from stored labels and arithmetic,
never from a model judging anything.

  1. extract 8 binary cues per case (model EXTRACTS; this is the part that works)
  2. label each case HARD/EASY by a median split on the plain-prompt ground-truth score
  3. compute cue validities by pairwise leave-one-out (pure arithmetic)
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import statistics as st
import threading

from harness.io import load_cases, load_config, read_jsonl, resolve
from harness.model_client import ModelClient
from procedures.ttb import CUES, extract_cues, fit_validities


def main() -> int:
    cfg = load_config(resolve("configs_ladder/llama70b.yaml"))
    model = cfg["models"]["condition"]
    cases = load_cases(resolve(cfg["paths"]["cases"]))
    client = ModelClient(cfg, quiet=True)

    # ---- labels: median split on the A0 (plain prompt) ground-truth score from G3 ----
    runs = {r["run_id"]: r for r in read_jsonl(resolve("results/g3/runs.jsonl"))}
    per = collections.defaultdict(list)
    for g in read_jsonl(resolve("results/g3/ground_truth_scores.jsonl")):
        r = runs.get(g["run_id"])
        if r and r["arm"] == "A0":
            per[r["case_id"]].append(g["score"])
    scores = {c: st.mean(v) for c, v in per.items()}
    med = st.median(scores.values())
    labels = {c: int(s <= med) for c, s in scores.items()}   # 1 = HARD
    print(f"labels from A0 ground-truth scores, median={med:.2f}: "
          f"HARD={sum(labels.values())}  EASY={len(labels)-sum(labels.values())}")

    # ---- cue extraction ----
    table, spans = {}, {}
    lock = threading.Lock()

    def one(case):
        got = extract_cues(case["case_text"], client, model, 0)
        with lock:
            if got:
                table[case["id"]], spans[case["id"]] = got
            print(f"  cues {case['id']} {'ok' if got else 'FAILED'}", flush=True)

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(one, cases))

    print(f"\ncue extraction: {len(table)}/{len(cases)} cases")
    sv, stt = sum(spans.values()), len(table) * len(CUES)
    print(f"span verification: {sv}/{stt} = {sv/max(stt,1):.0%}")

    print("\ncue base rates (must vary - a constant cue carries no information):")
    for key, _ in CUES:
        vals = [table[c][key] for c in table]
        share = collections.Counter(vals).most_common(1)[0][1] / len(vals)
        print(f"  {key:<22} present {sum(vals):2d}/{len(vals)}  modal {share:.0%}"
              f"  {'DEGENERATE' if share > 0.80 else ''}")

    vals = fit_validities(table, labels)
    print("\nfitted cue validities (leave-none-out, for inspection):")
    for k, v, inv, d, c in vals:
        print(f"  {k:<22} validity {v:.3f}  {'(inverted)' if inv else '          '}"
              f"  discriminations {d:4d}  correct {c:4d}")

    out = resolve("results/ttb/context.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "validities": [list(v) for v in vals], "labels": labels,
        "cue_table": table, "n_train": len(table),
        "base_rate_label": int(sum(labels.values()) > len(labels) / 2),
        "median_score": med,
    }, indent=1), encoding="utf-8")
    print(f"\nwrote {out}")
    print("stats:", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
