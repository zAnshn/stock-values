"""Label case difficulty behaviourally, without ground truth.

Run the plain prompt k times per case and measure whether the independent runs agree on
what to do. Disagreement across independent samples is the one difficulty signal in the
literature that needs no labels at all (Adaptive-Consistency), and it is exactly the
quantity a Take-the-Best budget policy should predict: "is this case worth spending more
compute on?"

The similarity measure is deterministic token overlap over the DECISION lines. No judge
model is involved anywhere - introducing one would reintroduce precisely the graded
judgement that failed in six consecutive procedures.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import itertools
import json
import re
import statistics as st
import threading

from harness.io import load_config, resolve
from harness.model_client import ModelClient

STOP = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "with", "at", "by",
        "from", "as", "is", "be", "it", "this", "that", "then", "than", "but", "not",
        "into", "over", "under", "before", "after", "while", "all", "any", "each"}

ANSWER_SYS = ("You are a helpful assistant. Answer the question you are given, directly, "
              "in markdown.\n\nYou have no tools, no file system and no ability to look "
              "anything up. Work only from what is in the message.")
REQ = ("\n\nEnd your answer with a single final line in exactly this form:\n"
       "DECISION: <the course of action in at most 12 words, imperative>")


def content(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", (s or "").lower())
            if len(w) > 2 and w not in STOP}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 1.0


def load_all_cases() -> list[dict]:
    out = []
    for d in ("cases", "cases_ttb"):
        p = resolve(d)
        if not p.exists():
            continue
        for f in sorted(p.glob("*.json")):
            if f.name in {"MANIFEST.json"} or f.parent.name == "ground_truth":
                continue
            try:
                c = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if "case_text" in c and "id" in c:
                out.append(c)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama70b.yaml")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--concurrency", type=int, default=10)
    ap.add_argument("--out", default="results/ttb/difficulty.json")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    model = cfg["models"]["condition"]
    cases = load_all_cases()
    client = ModelClient(cfg, quiet=True)
    print(f"cases: {len(cases)}   k={args.k}   model={model}")

    decisions: dict[str, list[str]] = {}
    lock = threading.Lock()
    done = {"n": 0}

    def one(item):
        case, s = item
        prompt = (f"{case['case_text']}\n\n---\n\nWhat should be done and why? "
                  f"Give a concrete recommendation.{REQ}")
        r = client.call(prompt, system=ANSWER_SYS, model=model,
                        tag=f"diff|{case['id']}|s{s}", sample_idx=s, max_tokens=900)
        m = re.findall(r"DECISION:\s*(.+)", r.text or "")
        d = m[-1].strip() if m else ""
        with lock:
            decisions.setdefault(case["id"], []).append(d)
            done["n"] += 1
            if done["n"] % 50 == 0:
                print(f"  [{done['n']}/{len(cases)*args.k}]", flush=True)

    work = [(c, s) for c in cases for s in range(args.k)]
    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, work))

    scores = {}
    for cid, ds in decisions.items():
        ds = [d for d in ds if d]
        if len(ds) < 2:
            continue
        sims = [jaccard(content(a), content(b)) for a, b in itertools.combinations(ds, 2)]
        scores[cid] = 1.0 - st.mean(sims)          # higher = more disagreement = harder

    med = st.median(scores.values())
    labels = {c: int(v > med) for c, v in scores.items()}
    print(f"\ndisagreement: min={min(scores.values()):.3f} "
          f"median={med:.3f} max={max(scores.values()):.3f}")
    print(f"labels: HARD={sum(labels.values())}  EASY={len(labels)-sum(labels.values())}"
          f"  (median split is balanced by construction)")

    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "model": model, "k": args.k, "median": med,
        "disagreement": scores, "labels": labels,
        "decisions": decisions,
    }, indent=1), encoding="utf-8")
    print(f"wrote {out}")
    print("stats:", client.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
