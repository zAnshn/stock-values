"""Generate the larger case corpus for the TTB refit.

Design choice that matters: the seven cue-relevant features are ASSIGNED per case from a
balanced factorial-style plan, not left to emerge. A cue that is present in 100% or 0% of
cases carries no information (we measured exactly that: `multiple_objectives` 18/18 true,
`quantified_downside` 18/18 false). Assigning them independently guarantees each cue is
roughly 50/50 and uncorrelated with the others AND with difficulty - which is what the
validity estimation needs in order to mean anything.

No ground truth is produced. Difficulty is measured behaviourally afterwards
(scripts/label_difficulty.py), never asserted here.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import random
import threading

from harness.io import load_config, resolve
from harness.model_client import ModelClient

DOMAINS = [
    "regional logistics", "hospital operations", "precision manufacturing", "consumer fintech",
    "developer tooling", "two-sided marketplace", "grid-scale energy", "independent media",
    "commercial agriculture", "civil construction", "vocational education", "contract biotech",
    "specialty retail", "municipal services", "commercial insurance", "regional telecoms",
    "hotel group operations", "container shipping", "industrial minerals", "water utility",
    "veterinary services", "food processing", "aviation maintenance", "textile production",
    "waste management", "pharmacy chain", "legal services", "architectural practice",
    "sports club management", "commercial fishing", "district heating", "car dealership group",
    "language-learning platform", "medical devices", "packaging manufacture", "rail freight",
]

DIFFICULTY = [
    ("straightforward", "One consideration clearly dominates. A competent reader reaches "
     "the same answer quickly. Do not hide a trick in it."),
    ("contested", "A real trade-off between two or three objectives with incomplete "
     "information. Reasonable people would disagree about what to do."),
    ("hard", "The obvious framing is misleading: either the naively attractive option is "
     "wrong, or the right move is to buy information before deciding, or a tail risk "
     "dominates the expected case."),
]

FEATURES = [
    ("deadline", "State a specific deadline or date by which the decision must be made.",
     "Do not state any deadline or date for the decision."),
    ("conflict", "Include two estimates or forecasts that disagree with each other, or that "
     "come from people who disagree.",
     "Do not include conflicting estimates; figures in the case are consistent."),
    ("counterparty", "Make the outcome depend on one named counterparty, customer, supplier "
     "or partner.",
     "Do not make the outcome hinge on any single named counterparty."),
    ("recovery", "State explicitly that the money or assets involved could be recovered, "
     "resold, or redeployed.",
     "Do not say anything about whether the money or assets could be recovered."),
    ("precedent", "State that the organisation has done something comparable before.",
     "Do not mention any comparable prior experience."),
    ("shock", "Name a recent external event: a competitor move, a regulation, a market shift.",
     "Do not mention any recent external event."),
    ("downside", "Give a specific number for what is lost if the course of action fails.",
     "Do not quantify what is lost if it fails."),
]

SYS = ("You write realistic business decision cases for a research benchmark. You write "
       "the case text only, with no title, no preamble, no commentary and no markdown "
       "headings.")


def build_prompt(domain: str, diff_label: str, diff_desc: str, feats: dict) -> str:
    lines = [f"- {on if feats[name] else off}"
             for (name, on, off) in FEATURES]
    return (
        f"Write one business decision case set in {domain}.\n\n"
        f"DIFFICULTY: {diff_label}. {diff_desc}\n\n"
        f"The case must satisfy every one of these constraints:\n"
        + "\n".join(lines) +
        "\n\nAlso required:\n"
        "- 250 to 400 words.\n"
        "- Ex ante only: only what a decision-maker could know at the time. No outcome, no "
        "hindsight, no hint of which choice is right.\n"
        "- Concrete: an invented organisation name, real numbers, named people who hold "
        "different views.\n"
        "- End with the decision question.\n\n"
        "Write the case text now, and nothing else."
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama70b.yaml")
    ap.add_argument("--n", type=int, default=90)
    ap.add_argument("--concurrency", type=int, default=10)
    ap.add_argument("--outdir", default="cases_ttb")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    model = cfg["models"]["condition"]
    client = ModelClient(cfg, quiet=True)
    outdir = resolve(args.outdir)
    outdir.mkdir(exist_ok=True)

    plan = []
    for i in range(args.n):
        rng = random.Random(int(hashlib.sha256(f"case{i}".encode()).hexdigest()[:8], 16))
        feats = {name: rng.random() < 0.5 for name, *_ in FEATURES}
        plan.append((f"L{i+1:03d}", DOMAINS[i % len(DOMAINS)],
                     DIFFICULTY[i % 3], feats))

    lock, done = threading.Lock(), {"n": 0, "short": 0}

    def one(item):
        cid, domain, (dl, dd), feats = item
        p = outdir / f"{cid}.json"
        if p.exists():
            with lock:
                done["n"] += 1
            return
        r = client.call(build_prompt(domain, dl, dd, feats), system=SYS, model=model,
                        tag=f"gen|{cid}", max_tokens=1200)
        text = (r.text or "").strip()
        wc = len(text.split())
        if not text or wc < 200:
            with lock:
                done["short"] += 1
            return
        p.write_text(json.dumps({
            "id": cid, "domain": domain, "case_text": text,
            "intended_difficulty": dl,       # for inspection only; never used as a label
            "assigned_features": feats,      # ground truth for the E4 faithfulness check
            "created_by": "gen_cases.py",
        }, indent=1), encoding="utf-8")
        with lock:
            done["n"] += 1
            if done["n"] % 15 == 0:
                print(f"  [{done['n']}/{args.n}]", flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, plan))

    print(f"\nwritten: {len(list(outdir.glob('L*.json')))}  too short/failed: {done['short']}")
    print("stats:", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
