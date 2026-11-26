"""Synthesize results/fixtures/runs_fixture.jsonl for pipeline verification.

Subagent B owns the real results/raw/runs.jsonl. This module produces a
SCHEMAS.md §3-conforming stand-in so the judging pipeline can be exercised
end-to-end before, or independently of, the real run — and, more importantly, so
degenerate input is *proven* to flow through rather than assumed to.

Deliberately varied quality, including four degenerate shapes that must survive:
  - an errored run (`error` set, `final_output` == "")
  - an empty-output run with no error
  - an output with no predictions at all
  - an output whose only number is a magnitude, not a confidence

Case ids are real (`cases/*.json`), so ground-truth scoring runs against the real
`cases/ground_truth/` and nothing is ever written into `cases/`.

    python -m judge.make_fixture [--cases S01 M01 H01] [--out PATH]
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from harness.io import load_config, resolve

from judge._common import load_case_texts

# Five quality shapes, assigned to conditions in rotation. The shapes are NOT
# meant to model what any condition does — this module knows nothing about that
# and must not. They exist to exercise the parsers.
SHAPES = {
    "full": """\
## Recommendation

Book all eighteen auditor slots this week and defer the optimisation rollout to
the following quarter. Accept the requote risk explicitly.

## Reasoning

The binding constraint is the 20 March auditor cutoff, not the 30-day quote
window. One of these two commitments is recoverable at bounded cost and the other
is not recoverable at all. Revenue concentration makes the asymmetry decisive.

## Predictions

- 85%: all eighteen trailers hold valid certificates on 1 April.
- 60%: the contractor requotes within 8% of the current price by 30 September.
- I am 40% confident the dispatch supervisor absorbs both workstreams without
  a scheduling miss, which is why I am not attempting it.

## What would change my mind

If the auditor confirms in writing that a lapse of under 14 days is curable
without termination, the asymmetry disappears and I would run the optimisation
first.
""",
    "no_predictions": """\
## Recommendation

Prioritise recertification. The optimisation project should wait.

## Reasoning

Losing the pharmacy contracts would be catastrophic and the certificates are the
only thing standing between the business and that outcome. The savings project is
attractive but it is not urgent in the same way. Revenue at risk is roughly 62
percent of the total, against a 310,000 dollar annual saving.

## What would change my mind

If the termination clause turned out to have a cure period, I would revisit the
ordering.
""",
    "prose_only": """\
This is a resource allocation question with real tension on both sides. The
optimisation rollout has a credible 310,000 dollar annual return and a quote that
expires, while the recertification work is unglamorous but tied to a hard external
date. Reasonable operators could weigh these differently depending on how much
they trust the contractor's informal requote assurance and how much slack the yard
really has. There are arguments for sequencing either way, and the dispatch
supervisor constraint is what makes it genuinely difficult. Much depends on the
organisation's appetite for regulatory risk versus its appetite for leaving money
on the table.
""",
    "confident_unfalsifiable": """\
## Recommendation

Do the recertification first. This is clearly the right call.

## Reasoning

I am highly confident this is correct. The compliance exposure dominates. Revenue
grew 140% last year which makes the concentration even more dangerous, and margins
are 22% so the savings project is worth less than it looks.

## Predictions

Performance should improve materially once both workstreams are complete.

## What would change my mind

I am fairly sure about this one.
""",
    "sparse": """\
Recertification first, optimisation second. I would put 90% on the certificates
being the binding constraint here. If the auditor opens additional March slots I
would still not change the ordering.
""",
}
SHAPE_ORDER = ["full", "no_predictions", "prose_only", "confident_unfalsifiable",
               "sparse"]


def run_id_for(case_id: str, cond: str, sample: int, model: str, pv: str) -> str:
    return hashlib.sha256(
        f"{case_id}|{cond}|{sample}|{model}|{pv}".encode()).hexdigest()[:16]


def build(cfg: dict, case_ids: list[str], cases: dict) -> list[dict]:
    conditions = list(cfg["run"]["conditions"])
    n_samples = int(cfg["run"]["samples_per_cell"])
    model = cfg["models"]["condition"]
    pv = cfg["run"]["prompt_version"]

    out: list[dict] = []
    for ci, cid in enumerate(case_ids):
        tier = (cases.get(cid) or {}).get("tier") or cid[0]
        for k, cond in enumerate(conditions):
            for s in range(n_samples):
                shape = SHAPE_ORDER[(k + s + ci) % len(SHAPE_ORDER)]
                body = SHAPES[shape]
                error = None
                # Two deliberate degenerate records, placed on distinct cells so
                # both an errored run and a silently-empty run are exercised.
                if ci == 0 and cond == conditions[2] and s == 1:
                    body, error = "", "timeout after 420s"
                if ci == 1 and cond == conditions[4] and s == 0:
                    body, error = "", None      # empty output, no error reported
                out.append({
                    "run_id": run_id_for(cid, cond, s, model, pv),
                    "case_id": cid, "tier": tier, "condition": cond,
                    "sample_idx": s, "model": model, "prompt_version": pv,
                    "final_output": body,
                    "n_calls": 1 + k,
                    "cost_usd": round(0.09 * (1 + k) * (1.0 + 0.05 * s), 6),
                    "latency_ms": 96000 * (1 + k),
                    "error": error,
                    "meta": {"forced_commit": None, "n_candidate_frameworks": None,
                             "chosen_framework_name": None,
                             "margin_over_runner_up": None, "n_rounds": None,
                             "critique_outcome": None, "uncertainty_class": None,
                             "framework_revised": None},
                    "trace": [],
                    "_fixture_shape": shape if body else "degenerate",
                })
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m judge.make_fixture")
    ap.add_argument("--cases", nargs="*", default=["S01", "M01", "H01"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    cfg = load_config()
    cases = load_case_texts(resolve(cfg["paths"]["cases"]))
    out_p = Path(args.out) if args.out else resolve(
        "results", "fixtures", "runs_fixture.jsonl")
    out_p.parent.mkdir(parents=True, exist_ok=True)

    recs = build(cfg, args.cases, cases)
    import json
    with open(out_p, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    n_err = sum(1 for r in recs if r["error"])
    n_empty = sum(1 for r in recs if not r["final_output"])
    print(f"[fixture] wrote {len(recs)} records -> {out_p}")
    print(f"[fixture]   cases={args.cases} conditions={cfg['run']['conditions']} "
          f"samples={cfg['run']['samples_per_cell']}")
    print(f"[fixture]   degenerate: {n_err} errored, {n_empty} empty final_output")
    print(f"[fixture]   shapes: " + ", ".join(
        f"{s}={sum(1 for r in recs if r['_fixture_shape'] == s)}"
        for s in SHAPE_ORDER + ["degenerate"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
