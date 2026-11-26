"""Does a frontier model's estimate track the CASE, or just wobble?

E2 catches a constant emitter. It cannot tell an informative estimate from a noisy one -
both vary. This separates them: run the same elicitation k times per case and compare
between-case variance against within-case variance.

  ICC = var(case means) / total var.  ICC near 0 = noise. High ICC = the estimate is a
  property of the case, which is the minimum precondition for it to carry information.
"""
from __future__ import annotations
import argparse, collections, concurrent.futures as cf, statistics as st, threading
from harness.io import load_cases, load_config, resolve
from harness.model_client import ModelClient
from procedures.executed import _ask_json

SCHEMA = {"type":"object",
          "properties":{"probability_pct":{"type":"integer"}},
          "required":["probability_pct"],"additionalProperties":False}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/fable5.yaml")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--limit", type=int, default=12)
    args = ap.parse_args()
    cfg = load_config(resolve(args.config)); model = cfg["models"]["condition"]
    cases = load_cases(resolve("cases"))[: args.limit]
    client = ModelClient(cfg, quiet=True)
    vals = collections.defaultdict(list); lock = threading.Lock()

    def one(item):
        case, s = item
        r = _ask_json(client,
            f"{case['case_text']}\n\n---\n\nIt is twelve months from now and the main "
            f"course of action in this case has clearly failed, because a counterparty or "
            f"supplier did not do what was expected.\n\nWhat is your probability (0-100) "
            f"that this specific failure occurs?",
            model, f"sn|{case['id']}|s{s}", SCHEMA, 900, s)
        if r:
            with lock: vals[case["id"]].append(r["probability_pct"])

    work = [(c, s) for c in cases for s in range(args.k)]
    with cf.ThreadPoolExecutor(max_workers=8) as ex: list(ex.map(one, work))

    good = {c: v for c, v in vals.items() if len(v) >= 3}
    allv = [x for v in good.values() for x in v]
    means = [st.mean(v) for v in good.values()]
    within = st.mean([st.pvariance(v) for v in good.values()])
    between = st.pvariance(means)
    icc = between / (between + within) if (between + within) else 0.0
    print(f"model     : {model}")
    print(f"cases     : {len(good)}   k={args.k}   values={len(allv)}")
    print(f"range     : {min(allv)}..{max(allv)}   distinct={len(set(allv))}")
    print(f"between-case variance : {between:8.2f}")
    print(f"within-case  variance : {within:8.2f}")
    print(f"ICC                   : {icc:8.3f}   <- near 0 = noise, high = tracks the case")
    for c, v in sorted(good.items()): print(f"   {c}  {sorted(v)}")
    print("stats:", client.stats)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
