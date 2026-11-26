"""CLI entrypoint: run the condition ladder over the case set and write runs.jsonl.

    python -m harness.runner --config config.yaml [--tiers S] [--conditions C0,C2]
        [--samples 2] [--provider mock] [--dry-run] [--limit N] [--concurrency 5]
        [--cases-dir DIR] [--out FILE]

One cell = one (case_id, condition, sample_idx). Cells are independent, run on a thread
pool, and each writes its record the moment it finishes -- so an interrupted run leaves
usable partial data and a rerun resumes from it.

This module reads case files and writes results. It has no access to, and no reference
to, the stored outcomes; see DESIGN.md S4 and scripts/check_isolation.py.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from harness.io import load_cases, load_config, load_env, read_jsonl, resolve
from harness.model_client import AuthError, BudgetExceeded, ModelClient

ALL_CONDITIONS = ["C0", "C1", "C2", "C3", "C4"]

EXIT_OK = 0
EXIT_ALL_FAILED = 1
EXIT_BUDGET = 2
EXIT_AUTH = 3
EXIT_NO_WORK = 4

_print_lock = threading.Lock()


def say(msg: str = "") -> None:
    with _print_lock:
        print(msg, flush=True)


# ------------------------------------------------------------------ identity


def compute_run_id(case_id: str, condition: str, sample_idx: int, model: str,
                   prompt_version: str) -> str:
    """SCHEMAS.md S3: first 16 hex of sha256 over the five identity fields."""
    key = f"{case_id}|{condition}|{sample_idx}|{model}|{prompt_version}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def load_condition(cond: str):
    mod = importlib.import_module(f"conditions.{cond.lower()}")
    if not hasattr(mod, "run"):
        raise SystemExit(f"[runner] conditions.{cond.lower()} has no run()")
    return mod


# ---------------------------------------------------------------- projection


def _measured_per_call(calls_log: Path) -> dict[str, tuple[float, float, int]]:
    """Observed mean USD and mean latency per billed call, per condition.

    Cached and zero-cost calls are excluded: they would drag the mean toward a number
    that is not what the next real call costs or how long it takes. A condition with no
    billed calls yet is absent from the result and reported as UNMEASURED, never
    guessed -- an invented number labelled "measured" is worse than no number.
    """
    totals: dict[str, list[tuple[float, float]]] = {}
    for rec in read_jsonl(calls_log):
        if rec.get("cached"):
            continue
        cost = float(rec.get("cost_usd") or 0.0)
        if cost <= 0:
            continue
        tag = str(rec.get("tag") or "")
        cond = tag.split("|", 1)[0]
        if cond not in ALL_CONDITIONS:
            continue
        totals.setdefault(cond, []).append((cost, float(rec.get("latency_ms") or 0.0)))
    return {c: (sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v), len(v))
            for c, v in totals.items() if v}


def _fmt_hms(seconds: float) -> str:
    s = int(seconds)
    if s < 90:
        return f"{s}s"
    if s < 5400:
        return f"{s / 60:.0f}m"
    return f"{s / 3600:.1f}h"


def print_projection(cases: list[dict[str, Any]], conditions: list[str], samples: int,
                     done: set[tuple[str, str, int]], client: ModelClient,
                     out_path: Path, calls_log: Path, tiers: list[str],
                     concurrency: int) -> None:
    n_cases = len(cases)
    total_cells = n_cases * len(conditions) * samples
    remaining = [
        (c["id"], cond, s)
        for c in cases for cond in conditions for s in range(samples)
        if (c["id"], cond, s) not in done
    ]
    measured = _measured_per_call(calls_log)

    say("=== DRY RUN -- no model calls will be made ===")
    say(f"provider           : {client.kind}")
    say(f"cases              : {n_cases}  (tiers {','.join(tiers)})")
    say(f"conditions         : {','.join(conditions)}")
    say(f"samples per cell   : {samples}")
    say(f"concurrency        : {concurrency}")
    say(f"cells total        : {total_cells}")
    say(f"cells already done : {total_cells - len(remaining)}  (from {out_path})")
    say(f"cells to run       : {len(remaining)}")
    say("")

    hdr = (f"{'cond':<6}{'cells':>7}{'calls/cell':>12}{'est calls':>12}"
           f"{'meas $/call':>16}{'meas s/call':>13}{'est cost':>16}{'est wall':>11}")
    say(hdr)
    say("-" * len(hdr))

    tot_lo = tot_hi = 0
    cost_lo = cost_hi = 0.0
    call_seconds_hi = 0.0
    any_unmeasured: list[str] = []
    for cond in conditions:
        mod = load_condition(cond)
        lo, hi = getattr(mod, "EXPECTED_CALLS", (1, 1))
        cells = sum(1 for r in remaining if r[1] == cond)
        clo, chi = cells * lo, cells * hi
        tot_lo += clo
        tot_hi += chi
        if cond in measured:
            mean, lat_ms, n = measured[cond]
            cl, ch = clo * mean, chi * mean
            cost_lo += cl
            cost_hi += ch
            call_seconds_hi += chi * lat_ms / 1000.0
            mtxt = f"${mean:.4f}(n={n})"
            ltxt = f"{lat_ms / 1000:.0f}s"
            ctxt = f"${cl:.2f}-${ch:.2f}"
            wtxt = _fmt_hms(chi * lat_ms / 1000.0 / max(1, concurrency))
        else:
            any_unmeasured.append(cond)
            mtxt = ltxt = "UNMEASURED"
            ctxt = wtxt = "-"
        say(f"{cond:<6}{cells:>7}{f'{lo}-{hi}':>12}{f'{clo}-{chi}':>12}"
            f"{mtxt:>16}{ltxt:>13}{ctxt:>16}{wtxt:>11}")

    say("-" * len(hdr))
    partial = bool(any_unmeasured) and cost_hi > 0
    total_cost = ("-" if not cost_hi else
                  f"${cost_lo:.2f}-${cost_hi:.2f}" + ("*" if partial else ""))
    total_wall = ("-" if not call_seconds_hi else
                  _fmt_hms(call_seconds_hi / max(1, concurrency)) + ("*" if partial else ""))
    say(f"{'TOTAL':<6}{len(remaining):>7}{'':>12}{f'{tot_lo}-{tot_hi}':>12}"
        f"{'':>16}{'':>13}{total_cost:>16}{total_wall:>11}")
    say("")
    st = client.stats
    say(f"budget cap         : ${st['cap_usd']:.2f}")
    say(f"already spent      : ${st['spent_usd']:.4f} over {st['billed_calls']} billed calls")
    if cost_hi:
        headroom = st["cap_usd"] - st["spent_usd"]
        verdict = ("fits" if cost_hi <= headroom else
                   "EXCEEDS THE CAP at the upper bound")
        say(f"projection vs cap  : {verdict} (${headroom:.2f} headroom)")
    say("")
    say("Wall-clock estimate is calls x measured latency / concurrency. It ignores "
        "within-cell serialisation,")
    say("so it is a lower bound: C2-C4 call steps in sequence, and a cell can never "
        "finish faster than its own chain.")
    if any_unmeasured:
        say("")
        say(f"NOTE: per-call cost and latency are UNMEASURED for "
            f"{','.join(any_unmeasured)} -- no billed calls for those conditions exist "
            f"in {calls_log.name} yet.")
        say("      Nothing is projected for them and no number here is a guess. "
            "Totals marked * cover only the measured conditions.")
        say("      Run a Tier-S smoke on the real provider, then re-run --dry-run: "
            "the projection re-derives itself from observed spend (DESIGN S5).")


# -------------------------------------------------------------------- runner


def run_cell(case: dict[str, Any], cond: str, sample_idx: int, mod: Any,
             client: ModelClient, cfg: dict[str, Any]) -> dict[str, Any]:
    """Execute one cell and assemble the full SCHEMAS.md S3 record."""
    model = cfg.get("models", {}).get("condition", "claude-opus-5")
    pv = cfg.get("run", {}).get("prompt_version", "v1")
    head = {
        "run_id": compute_run_id(case["id"], cond, sample_idx, model, pv),
        "case_id": case["id"],
        "tier": case.get("tier"),
        "condition": cond,
        "sample_idx": sample_idx,
        "model": model,
        "prompt_version": pv,
    }
    body = mod.run(case, client, cfg, sample_idx)
    head.update(body)
    return head


def error_record(case: dict[str, Any], cond: str, sample_idx: int,
                 cfg: dict[str, Any], message: str) -> dict[str, Any]:
    from conditions._common import empty_meta

    model = cfg.get("models", {}).get("condition", "claude-opus-5")
    pv = cfg.get("run", {}).get("prompt_version", "v1")
    return {
        "run_id": compute_run_id(case["id"], cond, sample_idx, model, pv),
        "case_id": case["id"], "tier": case.get("tier"), "condition": cond,
        "sample_idx": sample_idx, "model": model, "prompt_version": pv,
        "final_output": "", "n_calls": 0, "cost_usd": 0.0, "latency_ms": 0,
        "error": message, "meta": empty_meta(), "trace": [],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="harness.runner",
                                 description="Run the PFC condition ladder.")
    ap.add_argument("--config", default=None)
    ap.add_argument("--tiers", default=None, help="comma list, e.g. S or S,M")
    ap.add_argument("--conditions", default=None, help="comma list, e.g. C0,C2")
    ap.add_argument("--samples", type=int, default=None)
    ap.add_argument("--provider", default=None, choices=["cli", "mock", "api"])
    ap.add_argument("--dry-run", action="store_true",
                    help="print a cost projection and exit without spending")
    ap.add_argument("--limit", type=int, default=None,
                    help="use at most N cases PER TIER (so --limit 1 smokes one S, "
                         "one M and one H rather than three of whichever tier sorts "
                         "first)")
    ap.add_argument("--concurrency", type=int, default=None)
    ap.add_argument("--cases-dir", default=None,
                    help="override paths.cases; used for fixture runs")
    ap.add_argument("--out", default=None,
                    help="override the runs.jsonl output path")
    ap.add_argument("--no-resume", action="store_true",
                    help="re-run cells that already have a clean record")
    args = ap.parse_args(argv)

    load_env()
    cfg = load_config(args.config)
    rcfg = cfg.get("run", {})

    conditions = ([c.strip().upper() for c in args.conditions.split(",") if c.strip()]
                  if args.conditions else list(rcfg.get("conditions", ALL_CONDITIONS)))
    unknown = [c for c in conditions if c not in ALL_CONDITIONS]
    if unknown:
        say(f"[runner] unknown condition(s): {','.join(unknown)}")
        return EXIT_NO_WORK
    tiers = ([t.strip().upper() for t in args.tiers.split(",") if t.strip()]
             if args.tiers else list(rcfg.get("tiers", ["S", "M", "H"])))
    samples = args.samples if args.samples is not None else int(
        rcfg.get("samples_per_cell", 2))
    concurrency = args.concurrency if args.concurrency is not None else int(
        rcfg.get("concurrency", 5))
    resume = (not args.no_resume) and bool(rcfg.get("resume", True))

    cases_dir = Path(args.cases_dir) if args.cases_dir else resolve(
        cfg.get("paths", {}).get("cases", "cases"))
    out_path = Path(args.out) if args.out else resolve(
        cfg.get("paths", {}).get("raw", "results/raw"), "runs.jsonl")
    calls_log = resolve(cfg.get("paths", {}).get("raw", "results/raw"), "calls.jsonl")

    cases = load_cases(cases_dir, tiers)
    cases.sort(key=lambda c: str(c.get("id")))
    if args.limit is not None:
        # Per tier, so a smoke run stays stratified. Taking the first N globally would
        # silently smoke-test one tier and call it coverage.
        seen: dict[str, int] = {}
        kept = []
        for c in cases:
            t = str(c.get("tier"))
            if seen.get(t, 0) >= args.limit:
                continue
            seen[t] = seen.get(t, 0) + 1
            kept.append(c)
        cases = kept
    if not cases:
        say(f"[runner] no cases matching tiers {','.join(tiers)} in {cases_dir}")
        say("[runner] nothing to do. If Subagent A has not written the case set yet, "
            "point --cases-dir at a fixture directory.")
        return EXIT_NO_WORK

    # --- resume ---------------------------------------------------------------
    done: set[tuple[str, str, int]] = set()
    if resume:
        for rec in read_jsonl(out_path):
            if rec.get("error"):
                continue  # a failed cell is work still outstanding
            done.add((rec.get("case_id"), rec.get("condition"),
                      int(rec.get("sample_idx", 0))))

    client = ModelClient(cfg, provider=args.provider, quiet=args.dry_run)

    if args.dry_run:
        print_projection(cases, conditions, samples, done, client, out_path,
                         calls_log, tiers, concurrency)
        return EXIT_OK

    mods = {c: load_condition(c) for c in conditions}
    cells = [(case, cond, s)
             for case in cases for cond in conditions for s in range(samples)]
    todo = [c for c in cells
            if (c[0]["id"], c[1], c[2]) not in done]
    skipped = len(cells) - len(todo)

    say(f"[runner] {len(cases)} cases x {len(conditions)} conditions x {samples} "
        f"samples = {len(cells)} cells")
    if skipped:
        say(f"[runner] resume: skipping {skipped} cells already complete in "
            f"{out_path.name}")
    say(f"[runner] provider={client.kind} concurrency={concurrency} out={out_path}")
    if not todo:
        say("[runner] nothing left to run.")
        return EXIT_OK

    from harness.io import append_jsonl

    stop = threading.Event()
    halt_reason: dict[str, str] = {}
    counters = {"done": 0, "ok": 0, "fail": 0, "cancelled": 0}
    total = len(todo)
    t_start = time.time()

    def work(cell: tuple[dict[str, Any], str, int]) -> None:
        case, cond, sidx = cell
        label = f"{case['id']}/{cond}/s{sidx}"
        if stop.is_set():
            with _print_lock:
                counters["cancelled"] += 1
            return
        t0 = time.time()
        rec: dict[str, Any] | None = None
        status = "ok"
        try:
            rec = run_cell(case, cond, sidx, mods[cond], client, cfg)
            if rec.get("error"):
                status = "FAIL"
        except AuthError as exc:
            halt_reason.setdefault("auth", str(exc))
            stop.set()
            rec = error_record(case, cond, sidx, cfg, f"AuthError: {exc}")
            status = "AUTH"
        except BudgetExceeded as exc:
            halt_reason.setdefault("budget", str(exc))
            stop.set()
            rec = error_record(case, cond, sidx, cfg, f"BudgetExceeded: {exc}")
            status = "BUDGET"
        except Exception as exc:  # a broken cell must not kill the run
            rec = error_record(case, cond, sidx, cfg,
                               f"{type(exc).__name__}: {exc}")
            status = "FAIL"
        try:
            append_jsonl(out_path, rec)
        except Exception as exc:  # pragma: no cover - disk failure
            say(f"[runner] FAILED TO WRITE {label}: {exc}")
        with _print_lock:
            counters["done"] += 1
            if status == "ok":
                counters["ok"] += 1
            else:
                counters["fail"] += 1
            i = counters["done"]
            print(f"[{i}/{total}] {label} {status} "
                  f"${rec.get('cost_usd', 0.0):.3f} {time.time() - t0:.1f}s",
                  flush=True)

    try:
        with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
            futures = [pool.submit(work, cell) for cell in todo]
            for f in as_completed(futures):
                f.result()
    except KeyboardInterrupt:
        stop.set()
        say("")
        say("[runner] interrupted -- draining in-flight cells. "
            "Re-run the same command to resume.")

    wall = time.time() - t_start
    st = client.stats
    say("")
    say("=== RUN COMPLETE ===")
    say(f"cells attempted  : {counters['done']}")
    say(f"  ok             : {counters['ok']}")
    say(f"  failed         : {counters['fail']}")
    say(f"  not started    : {counters['cancelled']}")
    say(f"skipped (resume) : {skipped}")
    say(f"model calls      : {st['billed_calls']} billed, {st['cache_hits']} cache hits")
    say(f"cost             : ${st['spent_usd']:.4f} of ${st['cap_usd']:.2f} cap")
    say(f"wall time        : {wall:.1f}s")
    say(f"output           : {out_path}")

    if "auth" in halt_reason:
        say("")
        say(f"[runner] ABORTED -- {halt_reason['auth']}")
        say("[runner] fix: run `claude setup-token` in a terminal, then re-run this "
            "command. Completed cells are kept and will be skipped on resume.")
        return EXIT_AUTH
    if "budget" in halt_reason:
        say("")
        say(f"[runner] STOPPED ON BUDGET -- {halt_reason['budget']}")
        say("[runner] all in-flight work was drained and written. Raise "
            "budget.hard_cap_usd or narrow --tiers/--conditions, then re-run to resume.")
        return EXIT_BUDGET
    if counters["done"] and counters["ok"] == 0:
        say("")
        say("[runner] every attempted cell failed -- see the `error` field in "
            f"{out_path.name}.")
        return EXIT_ALL_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
