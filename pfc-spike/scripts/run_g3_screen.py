"""G3 - screen. First gate that measures decision QUALITY rather than mechanism.

Five arms, identical except the middle block. Paired per case.

  A0   plain baseline
  A1   named only            "Apply a real-options commit threshold."
  A2   EXECUTED              the code-computed verdict, injected as a given
  A2r  RANDOMISED control    the same sentence shape, but the verdict and numbers are
                             drawn at random instead of computed from this case
  C    structure control     a generic set of headings, length-matched to A2

Pre-registered primary contrast: A2 - A1  (kill if < 0.15 or one-sided p >= 0.10)
Secondary and decisive for interpretation:
  A2 - A2r   if this is ~0, the procedure is measuring ANCHORING, not real options
  A2 - C     value beyond generic structure
  A1 - A0    predicted null (naming does nothing; already measured at 20/20 null)

Transport failures are logged separately from procedure failures - conflating them is
how three model rungs were nearly written off in G2.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import random
import threading
import time

from harness.io import append_jsonl, load_cases, load_config, resolve
from harness.model_client import ModelClient
from procedures.executed import PROCEDURES, _RHO, _SIGMA

DECISION_REQ = (
    "\n\nEnd your answer with a single final line in exactly this form:\n"
    "DECISION: <the course of action in at most 12 words, imperative>")
ANSWER_SYS = ("You are a helpful assistant. Answer the question you are given, directly, "
              "in markdown.\n\nYou have no tools, no file system and no ability to look "
              "anything up. Work only from what is in the message.")
ASK = "What should be done and why? Give a concrete recommendation."

# Length-matched to a typical A2 narration_fact (~55 words), but carrying no computed
# content whatsoever. This is what separates "the procedure helped" from "any extra
# paragraph of structure helped".
STRUCTURE_BLOCK = (
    "Work through the decision under these headings before answering: the size of the "
    "commitment involved; how uncertain the payoff is over the next two years; how much "
    "of the spend could be recovered if it went wrong; whether a cheaper way to buy "
    "information exists; and what the estimated return relative to the outlay is.")


def randomised_fact(case_id: str) -> str:
    """The anchoring control. Same sentence shape and register as the real computed
    fact, same numeric ranges - but drawn from a per-case RNG rather than from this
    case. If this moves outcomes as much as A2 does, we measured anchoring."""
    rng = random.Random(int(hashlib.sha256(f"anchor|{case_id}".encode()).hexdigest()[:8], 16))
    sb = rng.choice(list(_SIGMA))
    rb = rng.choice(list(_RHO))
    hurdle = round(rng.uniform(1.05, 3.45), 2)
    ratio = round(rng.uniform(0.6, 3.0), 2)
    verdict = rng.choice(["COMMIT", "WAIT", "PROBE"])
    return (f"Uncertainty {sb} (sigma={_SIGMA[sb]}), {rb} (rho={_RHO[rb]}). "
            f"Dixit-Pindyck hurdle implies committing only above a value/outlay ratio of "
            f"{hurdle}; the estimated ratio is {ratio}. Computed verdict: {verdict}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama70b.yaml")
    ap.add_argument("--procedure", default="RO")
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--out", default="results/g3/runs.jsonl")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    model = cfg["models"]["condition"]
    cases = load_cases(resolve(cfg["paths"]["cases"]))
    P = PROCEDURES[args.procedure]
    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    client = ModelClient(cfg, quiet=True)
    lock = threading.Lock()
    n = {"done": 0, "transport_fail": 0, "proc_fail": 0}
    work = [(c, s, arm) for c in cases for s in range(args.samples)
            for arm in ("A0", "A1", "A2", "A2r", "C")]
    total = len(work)
    t0 = time.time()

    def cell(item):
        case, s, arm = item
        ct = case["case_text"]
        mid, exec_ok, art = "", None, None

        if arm == "A0":
            mid = ""
        elif arm == "A1":
            mid = f"\n\n{P['named_instruction']}"
        elif arm == "C":
            mid = f"\n\n{STRUCTURE_BLOCK}"
        elif arm == "A2r":
            mid = ("\n\nThe following has been computed for this decision by an external "
                   f"procedure. Treat it as given and reason from it:\n\n{randomised_fact(case['id'])}")
        else:  # A2
            art = P["runner"](ct, client, model, sample_idx=s)
            exec_ok = art.get("executed", False)
            if not exec_ok:
                with lock:
                    n["proc_fail"] += 1
                mid = None
            else:
                mid = ("\n\nThe following has been computed for this decision by an external "
                       f"procedure. Treat it as given and reason from it:\n\n{art['narration_fact']}")

        if mid is None:
            rec = {"case_id": case["id"], "tier": case["tier"], "arm": arm, "sample": s,
                   "model": model, "final_output": "", "error": "procedure did not execute",
                   "failure_kind": "procedure", "artifact": (art or {}).get("artifact")}
        else:
            prompt = f"{ct}{mid}\n\n---\n\n{ASK}{DECISION_REQ}"
            r = client.call(prompt, system=ANSWER_SYS, model=model,
                            tag=f"g3|{arm}|{case['id']}", sample_idx=s, max_tokens=1400)
            if not r.ok:
                with lock:
                    n["transport_fail"] += 1
            rec = {"case_id": case["id"], "tier": case["tier"], "arm": arm, "sample": s,
                   "model": model, "final_output": r.text, "error": r.error,
                   "failure_kind": "transport" if r.error else None,
                   "cost_usd": r.cost_usd,
                   "artifact": (art or {}).get("artifact") if arm == "A2" else None}
        # run_id shape kept compatible with judge.ground_truth_scorer
        rec["run_id"] = hashlib.sha256(
            f"{case['id']}|{arm}|{s}|{model}|g3".encode()).hexdigest()[:16]
        rec["condition"] = arm
        rec["sample_idx"] = s
        append_jsonl(out, rec)
        with lock:
            n["done"] += 1
            if n["done"] % 20 == 0:
                print(f"  [{n['done']}/{total}]", flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(cell, work))

    print(f"\n[g3] {n['done']} cells in {time.time()-t0:.0f}s")
    print(f"     transport failures: {n['transport_fail']}   "
          f"procedure failures: {n['proc_fail']}   (reported separately by design)")
    print("    ", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
