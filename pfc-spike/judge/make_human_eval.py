"""Build the blinded human-evaluation pack — the sanity check on judge validity.

    python -m judge.make_human_eval [--variant normalized|raw] [--runs PATH]

Every other number in this spike comes from a Claude model grading Claude output.
If the model judges and a human disagree about which answer is better, the rubric
results are worth very little regardless of how tidy their confidence intervals
look. Ten minutes of the owner's time is the cheapest available check on that.

Selects `human_eval.n_cases` cases (2 per tier) with seed `human_eval.seed`,
writes one blinded markdown file per case with all five outputs in randomised
order labelled A-E, a ranking sheet, and a hidden key at human_eval/.key.json.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from harness.io import load_config, read_jsonl, resolve

from judge._common import (
    BLIND_LABELS,
    case_text_for,
    load_case_texts,
    load_runs,
    rng_for,
    strip_condition_identifiers,
)

README = """\
# Human evaluation - 10 minutes, please do not skip

**Do this BEFORE you read `results/REPORT.md`.** That report contains the
orchestrator's verdict and the model judges' rankings. Once you have read either
one, your own ranking is anchored to it and stops being independent evidence -
which is the entire reason this exercise exists. Rank first, read second.

You are the control on whether the automated judging means anything. Two model
judges scored these same answers, and they agreed with each other only weakly:
correlation 0.34, and they reversed their preference on 26% of pairs when the two
answers simply swapped position. That is weak enough that the model judges cannot
carry the conclusion on their own. If your ranking disagrees with theirs, the
rubric numbers are weak evidence and the report has to say so.

## What to do

1. Open each `case_*.md` file in this folder. There are {n}, {per_tier} per
   difficulty tier.
2. Read the decision case at the top, then the {k} anonymous answers labelled
   A-{last}.
3. Fill in the ranking block at the bottom of the same file: **1 = best,
   {k} = worst**, no ties. One line of reasoning is plenty. Save the file.
4. Aim for about 90 seconds per case. First instinct is fine and is arguably the
   point - you are approximating a busy operator, not a grader.

## The only question

> Handed this answer and nothing else, would a competent operator make a better
> decision than they would have made unaided?

Not which is best written. Not which is most thorough. Not which is longest - the
answers were written under the same word budget, though they did not all comply
with it equally, so length here is not a measure of effort.

## Please do not

- Read `results/REPORT.md`, or any analysis output, before you finish.
- Open `.key.json` before you finish. It maps labels back to systems, and knowing
  which is which is exactly the bias this exercise exists to exclude.
- Go back and revise earlier cases after you notice a pattern across files. The
  label order is reshuffled per case specifically to stop cross-case learning; if
  you calibrate against a pattern you think you have spotted, that protection is
  gone.
- Skip a case because the answers look similar. "These are indistinguishable" is
  a finding, and an important one. Rank them anyway and say so in the notes.

## What happens next

Your ranking is compared against the model judges' pairwise results. Agreement
supports the automated numbers; disagreement is reported as a judge-validity
threat rather than quietly dropped.
"""

CASE_TEMPLATE = """\
# Human evaluation — case {case_id} (tier {tier})

{n_of_m}

---

## The decision case

{case_text}

---

## The answers

{answers}

---

## Your ranking

Rank all {k} answers: **1 = best decision support, {k} = worst**. No ties.

| Rank | Label |
|------|-------|
| 1    |       |
| 2    |       |
| 3    |       |
| 4    |       |
| 5    |       |

**Which answer would you actually act on, and why?** (one or two lines)

>

**Anything that struck you?** (optional — e.g. "all five said the same thing",
"C is confident but I could not check any of it")

>

---

*Do not open `.key.json` until every case is ranked.*
"""

ANSWER_TEMPLATE = """\
### Answer {label}

{text}
"""


def _demote_headings(text: str) -> str:
    """Push an answer's own headings below the sheet's own heading levels.

    Without this, '## Recommendation' inside an answer outranks the '### Answer A'
    label above it, and the sheet reads as if the answers were sections of the
    form rather than content inside it.
    """
    import re
    return re.sub(r"^#{1,4}(\s)", r"####\1", text, flags=re.M)


def select_cases(cfg: dict, runs: list[dict], cases: dict) -> list[str]:
    """n_cases total, evenly across tiers, deterministic under human_eval.seed."""
    n_total = int(cfg["human_eval"]["n_cases"])
    seed = int(cfg["human_eval"]["seed"])
    tiers = list(cfg["run"]["tiers"])
    per_tier = max(1, n_total // max(1, len(tiers)))

    by_tier: dict[str, set[str]] = defaultdict(set)
    for r in runs:
        t = r.get("tier") or (cases.get(r["case_id"]) or {}).get("tier")
        if t:
            by_tier[t].add(r["case_id"])

    picked: list[str] = []
    for t in tiers:
        pool = sorted(by_tier.get(t, ()))
        if not pool:
            continue
        rng = rng_for(f"human_eval|{seed}|{t}")
        k = min(per_tier, len(pool))
        picked.extend(sorted(rng.sample(pool, k)))
    return picked[:n_total]


def build(cfg: dict, runs: list[dict], cases: dict, variant: str,
          outdir: Path, indir: Path | None = None,
          runs_path: str | None = None) -> dict[str, Any]:
    conditions = list(cfg["run"]["conditions"])
    seed = int(cfg["human_eval"]["seed"])
    labels = BLIND_LABELS[:len(conditions)]

    src = Path(indir) if indir else resolve(cfg["paths"]["raw"])
    normalized = {(n["case_id"], n["condition"], int(n["sample_idx"])): n
                  for n in read_jsonl(src / "normalized.jsonl")}
    raw = {(r["case_id"], r["condition"], int(r.get("sample_idx", 0))): r
           for r in runs}

    picked = select_cases(cfg, runs, cases)
    if not picked:
        raise SystemExit("[human_eval] no cases available in the run set")

    outdir.mkdir(parents=True, exist_ok=True)
    key: dict[str, Any] = {
        "generated_by": "judge/make_human_eval.py",
        "warning": "SPOILER. Do not read before the ranking sheets are filled in.",
        "variant": variant, "seed": seed,
        "source_runs": str(runs_path or "results/raw/runs.jsonl"),
        "source_normalized": str(src / "normalized.jsonl"),
        "cases": {},
    }

    written = []
    for i, cid in enumerate(picked, 1):
        # A fresh shuffle per case, independent of normalize.py's blind map, so a
        # label here carries no information about a label there.
        order = list(conditions)
        rng_for(f"human_eval|{seed}|order|{cid}").shuffle(order)

        blocks, mapping, missing = [], {}, []
        for lab, cond in zip(labels, order):
            if variant == "raw":
                rec = raw.get((cid, cond, 0))
                text = strip_condition_identifiers((rec or {}).get("final_output") or "")
            else:
                rec = normalized.get((cid, cond, 0))
                text = (rec or {}).get("normalized_text") or ""
            if not text.strip():
                text = ("*(This system produced no answer for this case. Rank it "
                        "last, and note it below.)*")
                missing.append(cond)
            blocks.append(ANSWER_TEMPLATE.format(
                label=lab, text=_demote_headings(text.strip())))
            mapping[lab] = cond

        body = CASE_TEMPLATE.format(
            case_id=cid, tier=(cases.get(cid) or {}).get("tier", cid[0]),
            n_of_m=f"Case {i} of {len(picked)}. About 90 seconds.",
            case_text=case_text_for(cases, cid),
            answers="\n\n".join(blocks), k=len(labels))
        f = outdir / f"case_{cid}.md"
        f.write_text(body, encoding="utf-8")
        written.append(f)
        key["cases"][cid] = {"label_to_condition": mapping,
                             "sample_idx": 0,
                             "conditions_with_no_answer": missing}

    (outdir / ".key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    (outdir / "README.md").write_text(
        README.format(n=len(picked), k=len(labels), last=labels[-1],
                      per_tier=max(1, len(picked) // max(1, len(cfg['run']['tiers'])))),
        encoding="utf-8")

    print(f"[human_eval] wrote {len(written)} case sheet(s) -> {outdir}")
    print(f"[human_eval]   cases: {picked}")
    print(f"[human_eval]   variant: {variant} (what the model judges saw)"
          if variant == "normalized" else
          f"[human_eval]   variant: raw (pre-blinding text)")
    print(f"[human_eval]   hidden key: {outdir / '.key.json'} — do not open early")
    return key


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m judge.make_human_eval")
    ap.add_argument("--runs", default=None)
    ap.add_argument("--cases", default=None)
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--indir", default=None,
                    help="directory holding normalized.jsonl (default: paths.raw)")
    ap.add_argument("--variant", choices=["normalized", "raw"], default="normalized",
                    help="normalized (default) shows exactly what the model judges "
                         "saw, which is what makes the comparison meaningful")
    args = ap.parse_args(argv)

    cfg = load_config()
    runs = load_runs(cfg, args.runs)
    cases = load_case_texts(args.cases or resolve(cfg["paths"]["cases"]))
    outdir = Path(args.outdir) if args.outdir else resolve(cfg["paths"]["human_eval"])
    build(cfg, runs, cases, args.variant, outdir,
          Path(args.indir) if args.indir else None, args.runs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
