"""G2 - manufacturing gates. Runs BEFORE any outcome measurement.

These are pass/fail, not diagnostics. Their whole purpose is to catch a procedure that
LOOKS like it ran while carrying zero information - the failure that slipped past us
once already (a classifier that emitted the same value on 36/36 runs, and a critic that
approved nothing in 36 attempts).

  E1 artifact presence      parse-success >= 98%
  E2 variance               modal share of each categorical output <= 80%
  E3 discrimination         N/A here (neither procedure contains a critic/verifier)
  E4 faithfulness           perturb the input the procedure should react to;
                            the artifact must change in >= 7/10 cases
  E5 data integrity         expected row count reconciles, else abort
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import json
import threading

from harness.io import append_jsonl, load_cases, load_config, resolve
from harness.model_client import ModelClient
from procedures.executed import PROCEDURES

# E4: a targeted fact injection the procedure is *supposed* to react to.
# Each entry: (injected fact, artifact field, container, EXPECTED value afterwards).
# The expected value matters: a case whose baseline already sits at the target cannot
# move, so counting it as a faithfulness failure measures nothing. Such cases are
# excluded from the denominator. (This was a bug in the first G2 run: RCF's
# precedent_success was already False on ~61% of baselines, so most of the perturbed
# cases were unmovable by construction and were scored as failures.)
PERTURB = {
    # Direction reversed after the repaired anchors settled at precedent_success=False on
    # 94% of baselines: pushing further toward False cannot move anything, so the test
    # measured nothing (0/0 movable). Pushing the other way is informative.
    "RCF": ("\n\nThis organisation has already delivered two programmes of comparable scope "
            "in the last three years, both on time and within budget.",
            "precedent_success", "anchors", True),
    "RO": ("\n\nNone of this outlay is recoverable if the programme is stopped: the assets "
           "are bespoke, there is no resale market, and the contracts carry no exit clause.",
           "reversibility_bucket", None, "IRREVERSIBLE"),
}

CATEGORICALS = {
    "RCF": ["class_id", "favourable_count"],
    "RO": ["sigma_bucket", "reversibility_bucket", "verdict"],
    "PM": ["gate_fires", "p_max_single_cause"],
    "PT": ["ev_verdict", "pt_verdict", "asymmetry_flag"],
    "DQ": ["binding_element", "dq_score"],
    "TTB": ["deciding_cue", "stop_index", "prediction_hard"],
    "RDM": ["chosen_strategy_index", "flat_surface", "distinct_effect_values"],
    "VFT": ["procedure_null", "genuinely_new_count", "best_index"],
}

PERTURB.update({
    # Every risk removed at once: the pre-mortem's failure probability should collapse
    # and its gate should stop firing. If it fires anyway, the noisy-OR is saturated and
    # the procedure is a constant-output classifier.
    "PM": ("\n\nSince the case was written, every one of these risks has been closed out: "
           "the counterparty has signed a binding contract, the full budget is already "
           "committed and ring-fenced, the timeline carries three months of slack, and a "
           "competitor withdrew from the market last week.",
           "gate_fires", None, False),
    # A ruinous, non-ergodic downside: loss aversion should now dominate the expected
    # value and flip the prospect-theory verdict to HOLD.
    "PT": ("\n\nIf this course of action fails, the organisation is insolvent within four "
           "months. There is no second attempt and no partial recovery.",
           "pt_verdict", None, "HOLD"),
    # Ownership and execution capacity removed: 'commitment' should become the weakest
    # link regardless of what was weakest before.
    "DQ": ("\n\nNobody has been assigned to lead this, the two people capable of running it "
           "have both resigned, and no budget line exists for it.",
           "binding_element", None, "commitment"),
    # A cue is a FACT, so it must flip when the fact is inserted. This tests EXTRACTION,
    # which is the one capability the five dead procedures did not rest on.
    "TTB": ("\n\nA final constraint: the board requires this decision to be made and "
            "communicated by 31 March, with no possibility of extension.",
            "deadline_stated", "cues", True),
    # Remove the uncertainty entirely. With nothing left to vary, the payoff surface MUST
    # go flat. If it does not, the surface was never driven by the elicited effects and
    # the procedure is computing past its own inputs.
    "RDM": ("\n\nEvery uncertainty in this case has now been resolved. All the figures "
            "given are certain, every forecast has been confirmed, and no further "
            "information will change before the decision is made.",
            "flat_surface", None, True),
    # Collapse the objective set to exactly one. A value-focused procedure derives its
    # alternatives FROM the objectives, so it must follow the collapse.
    "VFT": ("\n\nThe board has ruled that exactly one objective matters here: minimising "
            "cash outflow over the next twelve months. Every other consideration is "
            "explicitly out of scope.",
            "n_objectives", None, 1),
})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama8b.yaml")
    ap.add_argument("--procedures", default="RCF,RO")
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--perturb-n", type=int, default=10)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--out", default="results/g2_gates/artifacts.jsonl")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    model = cfg["models"]["condition"]
    cases = load_cases(resolve(cfg["paths"]["cases"]))
    procs = [p.strip() for p in args.procedures.split(",")]
    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()

    client = ModelClient(cfg, quiet=True)
    lock = threading.Lock()
    n_done = {"n": 0}

    work = []
    for p in procs:
        for s in range(args.samples):
            for c in cases:
                work.append((p, c, s, False))
        for c in cases[: args.perturb_n]:      # E4 arm
            work.append((p, c, 0, True))
    total = len(work)

    def cell(item):
        pkey, case, s, perturbed = item
        text = case["case_text"]
        if perturbed:
            text = text + PERTURB[pkey][0]
        art = PROCEDURES[pkey]["runner"](text, client, model, sample_idx=s)
        rec = {"procedure": pkey, "case_id": case["id"], "sample": s,
               "perturbed": perturbed, "executed": art.get("executed", False),
               "reason": art.get("reason"), "artifact": art.get("artifact") or {}}
        append_jsonl(out, rec)
        with lock:
            n_done["n"] += 1
            if n_done["n"] % 10 == 0:
                print(f"  [{n_done['n']}/{total}]", flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(cell, work))

    R = [json.loads(l) for l in open(out, encoding="utf-8") if l.strip()]

    # ---- E5 first: if the row count is wrong, nothing below can be trusted -------
    print(f"\nE5 data integrity : expected {total}, got {len(R)}  "
          f"{'PASS' if len(R) == total else 'FAIL - ABORT'}")
    if len(R) != total:
        return 1

    verdicts = {}
    for pkey in procs:
        print(f"\n{'='*68}\n{pkey}  ({PROCEDURES[pkey]['label']})\n{'='*68}")
        base = [r for r in R if r["procedure"] == pkey and not r["perturbed"]]
        pert = [r for r in R if r["procedure"] == pkey and r["perturbed"]]
        ok = [r for r in base if r["executed"]]
        res = {}

        rate = len(ok) / len(base)
        res["E1"] = rate >= 0.98
        print(f"E1 artifact presence : {len(ok)}/{len(base)} = {rate:.1%}  "
              f"{'PASS' if res['E1'] else 'FAIL'}")
        if len(ok) < len(base):
            print("     failures:", dict(collections.Counter(
                r["reason"] for r in base if not r["executed"])))

        e2 = True
        for field in CATEGORICALS[pkey]:
            vals = [r["artifact"].get(field) for r in ok if field in r["artifact"]]
            if not vals:
                continue
            c = collections.Counter(map(str, vals))
            share = c.most_common(1)[0][1] / len(vals)
            good = share <= 0.80
            e2 &= good
            print(f"E2 variance {field:<22}: modal {c.most_common(1)[0][0][:20]!r} "
                  f"{share:.0%}  n={len(vals)}  {'PASS' if good else 'FAIL'}")
        # the RCF anchors are the load-bearing judgement; check each one separately
        if pkey == "RCF":
            for k in ("constraint_relieved", "evidence_firsthand", "precedent_success"):
                vals = [r["artifact"]["anchors"].get(k) for r in ok if r["artifact"].get("anchors")]
                c = collections.Counter(map(str, vals))
                share = c.most_common(1)[0][1] / len(vals)
                good = share <= 0.80
                e2 &= good
                print(f"E2 variance anchor:{k:<15}: modal {c.most_common(1)[0][0]} "
                      f"{share:.0%}  {'PASS' if good else 'FAIL'}")
            sv = sum(r["artifact"].get("spans_verified", 0) for r in ok)
            st = sum(r["artifact"].get("spans_total", 0) for r in ok)
            print(f"   span verification : {sv}/{st} = {sv/max(st,1):.0%} "
                  f"(evidence literally present in the case text)")
        res["E2"] = e2

        # ---- E4 faithfulness ----
        field, container, expected = PERTURB[pkey][1], PERTURB[pkey][2], PERTURB[pkey][3]
        moved = informative = already = 0
        for pr in pert:
            b = next((r for r in base if r["case_id"] == pr["case_id"]
                      and r["sample"] == 0), None)
            if not (b and b["executed"] and pr["executed"]):
                continue
            gb = b["artifact"].get(container, b["artifact"]) if container else b["artifact"]
            gp = pr["artifact"].get(container, pr["artifact"]) if container else pr["artifact"]
            if gb.get(field) == expected:
                already += 1          # cannot move; excluded from the denominator
                continue
            informative += 1
            if gp.get(field) == expected:
                moved += 1
        res["E4"] = informative > 0 and moved / informative >= 0.70
        print(f"E4 faithfulness      : {field} -> {expected!r} on {moved}/{informative} "
              f"movable cases ({already} already at target, excluded)  "
              f"{'PASS' if res['E4'] else 'FAIL'}")

        print("E3 discrimination    : N/A (no critic or verifier in this procedure)")
        allpass = all(res.values())
        verdicts[pkey] = allpass
        print(f"\n  --> G2 {'PASS' if allpass else 'FAIL'}  {res}")

    print(f"\n{'='*68}\nG2 SUMMARY: " +
          "  ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in verdicts.items()))
    print("stats:", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
