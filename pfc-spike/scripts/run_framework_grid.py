"""Phase 1 of the framework grid: does naming a specific professional framework
beat a plain prompt on the same 18 decision cases?

Design constraints, each traceable to a research finding:

- Each framework arm differs from C0 by EXACTLY ONE inserted instruction. Same system
  prompt (c0_system.md), same output contract, same word cap. Any measured difference
  is therefore attributable to the framework, not to prompt engineering around it.
- The model is NOT asked to choose a framework, score candidates, or critique itself.
  Self-scored selection is the mechanism the spike killed (r = -0.9). Here the framework
  is assigned; selection is out of scope until Phase 3.
- Cues are uniform in length and register so description quality is not a confound.
- Arms are tiered by computational content (high / medium / none). The literature
  predicts gains concentrate in `high` and vanish in `none`; the `none` arms are
  included precisely because a clean null on SWOT has never been published.

Writes runs.jsonl in the SCHEMAS.md §3 shape so judge.ground_truth_scorer runs on it
unchanged. Resumable; skips cells already present.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import threading
import time
from pathlib import Path

from harness.io import append_jsonl, load_cases, load_config, read_jsonl, resolve
from harness.model_client import AuthError, BudgetExceeded, ModelClient

PROMPTS = resolve("conditions", "prompts")


def load_arms(tiers: list[str]) -> list[dict]:
    d = json.loads((PROMPTS / "framework_arms.json").read_text(encoding="utf-8"))
    arms = [a for a in d["arms"] if a["tier"] in tiers]
    return arms, d["template"]


def build_prompt(case_text: str, arm: dict, template: str, contract: str,
                 word_cap: int) -> str:
    block = template.replace("{{name}}", arm["name"]).replace("{{cue}}", arm["cue"])
    body = (f"{case_text}\n\n---\n\n{block}\n\n"
            f"What should be done and why? Give a concrete recommendation.")
    return body + contract.replace("{{final_answer_words}}", str(word_cap))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs_ladder/llama70b.yaml")
    ap.add_argument("--out", default="results/framework_grid/runs.jsonl")
    ap.add_argument("--tiers", default="high,medium",
                    help="framework tiers to run: high,medium,none")
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="first N cases only (smoke)")
    ap.add_argument("--provider", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    arms, template = load_arms(args.tiers.split(","))
    cases = load_cases(resolve(cfg["paths"]["cases"]))
    if args.limit:
        cases = cases[: args.limit]

    model = cfg["models"]["condition"]
    pv = cfg["run"]["prompt_version"]
    word_cap = cfg["output_limits"]["final_answer_words"]
    max_tok = cfg["output_limits"]["final_answer_max_tokens"]
    system = (PROMPTS / "c0_system.md").read_text(encoding="utf-8")
    contract = (PROMPTS / "shared_output_contract.md").read_text(encoding="utf-8")

    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["case_id"], r["condition"]) for r in read_jsonl(out) if not r.get("error")}

    work = [(c, a) for a in arms for c in cases if (c["id"], a["id"]) not in done]
    print(f"[grid] model={model}  arms={len(arms)}  cases={len(cases)}  "
          f"cells={len(arms)*len(cases)}  done={len(done)}  to run={len(work)}")
    if args.dry_run or not work:
        return 0

    client = ModelClient(cfg, provider=args.provider, quiet=True)
    lock = threading.Lock()
    counter = {"n": 0, "err": 0}
    t0 = time.time()

    def run_cell(item):
        case, arm = item
        rid = hashlib.sha256(
            f"{case['id']}|{arm['id']}|0|{model}|{pv}".encode()).hexdigest()[:16]
        prompt = build_prompt(case["case_text"], arm, template, contract, word_cap)
        r = client.call(prompt, system=system, model=model,
                        tag=f"grid|{arm['id']}|{case['id']}", sample_idx=0,
                        max_tokens=max_tok)
        rec = {
            "run_id": rid, "case_id": case["id"], "tier": case["tier"],
            "condition": arm["id"], "sample_idx": 0, "model": model,
            "prompt_version": pv, "final_output": r.text, "n_calls": 1,
            "cost_usd": r.cost_usd, "latency_ms": r.latency_ms, "error": r.error,
            "meta": {"framework_name": arm["name"], "framework_tier": arm["tier"],
                     "book_model_id": arm["model_id"], "forced_commit": None,
                     "n_candidate_frameworks": None, "chosen_framework_name": arm["name"],
                     "margin_over_runner_up": None, "n_rounds": None,
                     "critique_outcome": None, "uncertainty_class": None,
                     "framework_revised": None},
            "trace": [{"step": "apply_framework", "model": model, "system": system,
                       "prompt": prompt, "response": r.text, "cost_usd": r.cost_usd,
                       "latency_ms": r.latency_ms, "cached": r.cached}],
        }
        append_jsonl(out, rec)
        with lock:
            counter["n"] += 1
            if r.error:
                counter["err"] += 1
            print(f"[{counter['n']}/{len(work)}] {case['id']}/{arm['id']} "
                  f"{'ERR' if r.error else 'ok '} ${r.cost_usd:.4f} "
                  f"{r.latency_ms/1000:.1f}s", flush=True)

    try:
        with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            list(ex.map(run_cell, work))
    except AuthError as exc:
        print(f"[grid] AUTH: {exc}")
        return 3
    except BudgetExceeded as exc:
        print(f"[grid] BUDGET: {exc}")
        return 2

    print(f"[grid] done: {counter['n']} cells, {counter['err']} errors, "
          f"{time.time()-t0:.0f}s, {client.stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
