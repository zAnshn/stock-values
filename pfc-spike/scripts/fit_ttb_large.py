"""Fit TTB over the 108-case corpus, and measure extraction accuracy against a KNOWN truth.

The generated cases carry `assigned_features`: the seven cue-relevant facts were dictated
when the case was written, so for those 90 cases we know whether a deadline is present
because we ordered it. That gives the first direct measurement of extraction accuracy in
the whole programme - 90 cases x 7 features = 630 checkable points - rather than inferring
it from variance patterns.

This is the decisive test of the class finding: every judged quantity across six
procedures collapsed to a stock value. If extraction scores high against a known truth
while judgement did not, the boundary is measured, not merely inferred.
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import threading

from harness.io import load_config, resolve
from harness.model_client import ModelClient
from procedures.ttb import CUES, extract_cues, fit_validities
from scripts.label_difficulty import load_all_cases

# assigned_features key -> cue key
FEATURE_TO_CUE = {
    "deadline": "deadline_stated",
    "conflict": "numbers_conflict",
    "counterparty": "single_counterparty",
    "recovery": "recovery_stated",
    "precedent": "precedent_stated",
    "shock": "external_shock",
    "downside": "quantified_downside",
}


def main() -> int:
    cfg = load_config(resolve("configs_ladder/llama70b.yaml"))
    model = cfg["models"]["condition"]
    cases = load_all_cases()
    client = ModelClient(cfg, quiet=True)

    diff = json.loads((resolve("results/ttb/difficulty.json")).read_text(encoding="utf-8"))
    labels = diff["labels"]
    print(f"cases={len(cases)}  labelled={len(labels)}  "
          f"HARD={sum(labels.values())} EASY={len(labels)-sum(labels.values())}")

    table, spans = {}, {}
    lock, done = threading.Lock(), {"n": 0}

    def one(case):
        got = extract_cues(case["case_text"], client, model, 0)
        with lock:
            if got:
                table[case["id"]], spans[case["id"]] = got
            done["n"] += 1
            if done["n"] % 20 == 0:
                print(f"  cues [{done['n']}/{len(cases)}]", flush=True)

    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(one, cases))

    print(f"\nextraction: {len(table)}/{len(cases)} cases")
    sv, stt = sum(spans.values()), len(table) * len(CUES)
    print(f"spans verified: {sv}/{stt} = {sv/max(stt,1):.0%}")

    # ---- THE DECISIVE MEASUREMENT: extraction vs a truth we dictated ----------------
    by_id = {c["id"]: c for c in cases}
    tp = fp = fn = tn = 0
    per_cue = collections.defaultdict(lambda: [0, 0])
    for cid, cues in table.items():
        af = by_id[cid].get("assigned_features")
        if not af:
            continue
        for fkey, ckey in FEATURE_TO_CUE.items():
            truth, got = bool(af[fkey]), bool(cues[ckey])
            per_cue[ckey][1] += 1
            per_cue[ckey][0] += int(truth == got)
            if truth and got:
                tp += 1
            elif got and not truth:
                fp += 1
            elif truth and not got:
                fn += 1
            else:
                tn += 1
    tot = tp + fp + fn + tn
    if tot:
        print(f"\n=== EXTRACTION ACCURACY vs dictated truth ({tot} checkable points) ===")
        print(f"  overall accuracy {(tp+tn)/tot:.1%}   "
              f"precision {tp/max(tp+fp,1):.1%}   recall {tp/max(tp+fn,1):.1%}")
        for ckey, (ok, n) in sorted(per_cue.items(), key=lambda x: -x[1][0]/max(x[1][1],1)):
            print(f"    {ckey:<22} {ok:3d}/{n:3d} = {ok/max(n,1):.0%}")

    print("\ncue base rates as EXTRACTED (a constant cue carries no information):")
    for key, _ in CUES:
        vals = [table[c][key] for c in table]
        share = collections.Counter(vals).most_common(1)[0][1] / len(vals)
        print(f"  {key:<22} present {sum(vals):3d}/{len(vals)}  modal {share:.0%}"
              f"  {'DEGENERATE' if share > 0.80 else ''}")

    vals = fit_validities(table, labels)
    print("\nfitted cue validities (leave-none-out):")
    for k, v, inv, d, c in vals:
        print(f"  {k:<22} validity {v:.3f} {'(inv)' if inv else '     '}"
              f"  discriminations {d:5d}  correct {c:5d}")

    out = resolve("results/ttb/context.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "validities": [list(v) for v in vals], "labels": labels,
        "cue_table": table, "n_train": len(table),
        "base_rate_label": int(sum(labels.values()) > len(labels) / 2),
        "extraction_accuracy": (tp + tn) / tot if tot else None,
    }, indent=1), encoding="utf-8")
    print(f"\nwrote {out}")
    print("stats:", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
