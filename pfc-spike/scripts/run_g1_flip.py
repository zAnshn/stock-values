"""G1 - decision-flip probe. The cheapest possible falsification of "this procedure
does nothing": if the executed procedure never changes the final decision relative to
merely naming it, it cannot move any downstream metric, and it dies here for ~$1.

NO quality scoring happens in this gate. We only ask: does the decision differ?

Arms, identical in every respect except the middle:
  A1 (named)    baseline prompt + "Apply <procedure>."            -> DECISION line
  A2 (executed) baseline prompt + a CODE-COMPUTED fact from the   -> DECISION line
                procedure's artifact

Kill criterion: <=1 of 18 decisions differ.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import threading
import time

from harness.io import append_jsonl, load_cases, load_config, resolve
from harness.model_client import ModelClient
from procedures.executed import PROCEDURES

DECISION_REQ = (
    "\n\nEnd your answer with a single final line in exactly this form:\n"
    "DECISION: <the course of action in at most 12 words, imperative>"
)
ANSWER_SYS = ("You are a helpful assistant. Answer the question you are given, directly, "
              "in markdown.\n\nYou have no tools, no file system and no ability to look "
              "anything up. Work only from what is in the message.")


def extract_decision(text: str) -> str | None:
    if not text:
        return None
    m = re.findall(r"DECISION:\s*(.+)", text)
    return m[-1].strip().rstrip(".").strip() if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama8b.yaml")
    ap.add_argument("--procedures", default="RCF,RO")
    ap.add_argument("--out", default="results/g1_flip/runs.jsonl")
    ap.add_argument("--concurrency", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    model = cfg["models"]["condition"]
    cases = load_cases(resolve(cfg["paths"]["cases"]))
    if args.limit:
        cases = cases[: args.limit]
    procs = [p.strip() for p in args.procedures.split(",")]
    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    client = ModelClient(cfg, quiet=True)
    lock = threading.Lock()
    done = {"n": 0}
    total = len(cases) * len(procs)
    t0 = time.time()

    def cell(item):
        case, pkey = item
        P = PROCEDURES[pkey]
        ct = case["case_text"]

        # ---- A1: named only -------------------------------------------------
        p1 = (f"{ct}\n\n---\n\n{P['named_instruction']}\n\n"
              f"What should be done and why? Give a concrete recommendation."
              f"{DECISION_REQ}")
        r1 = client.call(p1, system=ANSWER_SYS, model=model,
                         tag=f"g1|{pkey}|A1|{case['id']}", max_tokens=900)

        # ---- A2: execute the procedure, then narrate FROM the computed fact --
        art = P["runner"](ct, client, model)
        if art.get("executed"):
            p2 = (f"{ct}\n\n---\n\nThe following has been computed for this decision by an "
                  f"external procedure. Treat it as given and reason from it:\n\n"
                  f"{art['narration_fact']}\n\n"
                  f"What should be done and why? Give a concrete recommendation."
                  f"{DECISION_REQ}")
            r2 = client.call(p2, system=ANSWER_SYS, model=model,
                             tag=f"g1|{pkey}|A2|{case['id']}", max_tokens=900)
            a2_text, a2_cost = r2.text, r2.cost_usd
        else:
            a2_text, a2_cost = "", 0.0

        rec = {
            "case_id": case["id"], "tier": case["tier"], "procedure": pkey, "model": model,
            "a1_text": r1.text, "a1_decision": extract_decision(r1.text),
            "a2_text": a2_text, "a2_decision": extract_decision(a2_text),
            "executed": art.get("executed", False),
            "exec_reason": art.get("reason"),
            "artifact": art.get("artifact"),
            "narration_fact": art.get("narration_fact"),
            "cost_usd": r1.cost_usd + a2_cost,
        }
        append_jsonl(out, rec)
        with lock:
            done["n"] += 1
            print(f"[{done['n']}/{total}] {case['id']}/{pkey} "
                  f"exec={'Y' if rec['executed'] else 'N'} "
                  f"A1={str(rec['a1_decision'])[:34]!r} A2={str(rec['a2_decision'])[:34]!r}",
                  flush=True)

    work = [(c, p) for p in procs for c in cases]
    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(cell, work))

    print(f"\n[g1] {done['n']} cells in {time.time()-t0:.0f}s  {client.stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
