"""Shared helpers for the judging pipeline (Subagent C).

Deliberately small. Transport, caching, retries and cost accounting live in
harness/model_client.py and are never reimplemented here (SCHEMAS.md §9).

ISOLATION NOTE: nothing in judge/ may import from or read conditions/. The judge
is blind to what each condition does internally; it sees only anonymous outputs.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import random
import re
import threading
import time
from pathlib import Path
from typing import Any

from harness.io import append_jsonl, load_config, read_jsonl, resolve

# ---------------------------------------------------------------- constants

BLIND_LABELS = ["A", "B", "C", "D", "E"]
RUBRIC_AXES = [
    "framework_fit",
    "assumption_surfacing",
    "falsifiability",
    "actionability",
    "calibration_readiness",
]
TEMPLATE_SECTIONS = [
    "Recommendation",
    "Reasoning",
    "Predictions",
    "What would change my mind",
]
NOT_PROVIDED = "[NOT PROVIDED]"

# Fixed seeds so every deterministic choice in the pipeline is reproducible.
LEAKAGE_SEED = 90210

# Fallbacks only. Real values come from config.yaml:output_limits, which is the
# single source of truth (SPIKE_BRIEF §7); nothing downstream hardcodes a cap.
_DEFAULT_LIMITS = {"judge_max_tokens": 1000, "normalizer_max_tokens": 1600,
                   "final_answer_words": 900}


def output_limit(cfg: dict[str, Any], key: str) -> int:
    lim = cfg.get("output_limits") or {}
    v = lim.get(key, _DEFAULT_LIMITS.get(key))
    return int(v)


# ------------------------------------------------------------ deterministic

def stable_seed(*parts: str) -> int:
    """Reproducible integer seed across processes.

    Python's builtin hash() on str is salted per-process (PYTHONHASHSEED), so it
    cannot be used for anything that must reproduce across runs. sha256 can.
    """
    h = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(h[:12], 16)


def rng_for(*parts: str) -> random.Random:
    return random.Random(stable_seed(*parts))


# ------------------------------------------------------- condition scrubbing

# Literal condition ids. Word-boundary guarded so "C0" in "C0RE" survives and
# ordinary prose like "0.5C" is untouched.
_COND_ID_RE = re.compile(r"(?<![A-Za-z0-9_])C[0-4](?![A-Za-z0-9_])")

# Role names and scaffolding meta-commentary that would betray which condition
# produced an output. Replaced with neutral wording, not deleted, so sentence
# structure (and therefore length) is preserved as far as possible.
_SCAFFOLD_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(the\s+)?critic(?:'s|s)?\b", re.I), "a reviewer"),
    (re.compile(r"\b(the\s+)?synthesi[sz]er(?:'s|s)?\b", re.I), "a reviewer"),
    (re.compile(r"\b(the\s+)?red[-\s]?team(?:er|ing)?\b", re.I), "a reviewer"),
    (re.compile(r"\b(the\s+)?devil'?s advocate\b", re.I), "a reviewer"),
    (re.compile(r"\b(the\s+)?adversar(?:y|ial reviewer)\b", re.I), "a reviewer"),
    (re.compile(r"\bcondition\s+C?[0-4]\b", re.I), "this system"),
    (re.compile(r"\bbaseline\s+condition\b", re.I), "this system"),
    (re.compile(r"\bablation\b", re.I), "variation"),
    (re.compile(r"\bscaffold(?:ing|ed)?\b", re.I), "process"),
    # Framework-selection meta-commentary: "candidate framework 2", "I generated
    # three candidate frameworks", "framework selection round 1", etc.
    (re.compile(r"\bcandidate\s+frameworks?\b", re.I), "framing"),
    (re.compile(r"\bframework\s+(?:selection|bake[-\s]?off|tournament)\b", re.I),
     "framing choice"),
    (re.compile(r"\bfit[-\s]?score(?:s)?\b", re.I), "assessment"),
    (re.compile(r"\bmargin\s+over\s+runner[-\s]?up\b", re.I), "assessment"),
    (re.compile(r"\brunner[-\s]?up\b", re.I), "the alternative"),
    (re.compile(r"\bforced\s+commit(?:ment)?\b", re.I), "decision"),
    (re.compile(r"\bround\s+[12]\s+critique\b", re.I), "review"),
    (re.compile(r"\bcritique\s+round\s*\d*\b", re.I), "review"),
    (re.compile(r"\buncertainty\s+class\b", re.I), "uncertainty"),
    (re.compile(r"\b(?:step|phase|stage)\s+\d\s*[:—-]\s*(?:critique|synthesis|"
                r"candidate generation|framework selection)\b", re.I), "review"),
]

# Headers that betray scaffolding. Matched only at heading position.
_SCAFFOLD_HEADING_RE = re.compile(
    r"^#{1,6}\s*(?:critic|synthesi[sz]er|red[-\s]?team|candidate frameworks?|"
    r"framework selection|framework candidates|critique(?:\s+round\s*\d*)?|"
    r"revision(?:\s+pass)?|meta[-\s]?reasoning|self[-\s]?critique|"
    r"role\s*[:—-].*|round\s*\d+.*)\s*$",
    re.I | re.M,
)


def strip_condition_identifiers(text: str) -> str:
    """Remove artefacts that would let a judge infer which condition wrote this.

    Applied BEFORE the text is shown to any model (normalizer, judge, ground-truth
    scorer) and AGAIN to normalizer output, in case the normalizer reintroduced one.
    """
    if not text:
        return text
    out = _SCAFFOLD_HEADING_RE.sub("### Notes", text)
    # Phrase rules run BEFORE the bare-id rule: "condition C3" must collapse as a
    # whole, otherwise the id is replaced first and "Condition this system" is left
    # behind — a scaffolding tell that survives scrubbing.
    for pat, repl in _SCAFFOLD_PATTERNS:
        out = pat.sub(repl, out)
    out = _COND_ID_RE.sub("this system", out)
    return out


# ------------------------------------------------------------------ loading

def default_runs_path(cfg: dict[str, Any]) -> Path:
    return resolve(cfg["paths"]["raw"], "runs.jsonl")


def load_runs(cfg: dict[str, Any], runs_path: str | Path | None = None) -> list[dict]:
    p = Path(runs_path) if runs_path else default_runs_path(cfg)
    if not p.exists():
        raise SystemExit(
            f"[judge] runs file not found: {p}\n"
            f"        Subagent B writes results/raw/runs.jsonl. For pipeline\n"
            f"        verification pass --runs results/fixtures/runs_fixture.jsonl")
    runs = read_jsonl(p)
    if not runs:
        raise SystemExit(f"[judge] runs file is empty: {p}")
    return runs


def load_case_texts(cases_dir: str | Path) -> dict[str, dict[str, Any]]:
    """case_id -> case dict. Never touches cases/ground_truth/ (DESIGN §4)."""
    d = Path(cases_dir)
    out: dict[str, dict[str, Any]] = {}
    if not d.exists():
        return out
    for f in sorted(d.glob("*.json")):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(c, dict) and "id" in c and "case_text" in c:
            out[c["id"]] = c
    return out


def case_text_for(cases: dict[str, dict], case_id: str) -> str:
    c = cases.get(case_id)
    if not c:
        return ("[case text unavailable — judge on the answer's internal decision "
                "quality only]")
    return str(c.get("case_text", "")).strip()


# ------------------------------------------------------------------- output

def out_path(cfg: dict[str, Any], name: str, outdir: str | Path | None = None) -> Path:
    base = Path(outdir) if outdir else resolve(cfg["paths"]["raw"])
    base.mkdir(parents=True, exist_ok=True)
    return base / name


def existing_keys(path: Path, keyfn, *, skip_errored: bool = True) -> set:
    """Resumability: the set of work units already SUCCESSFULLY completed.

    `skip_errored=True` (the default, and the only correct setting for resume)
    means a row carrying `error` does NOT mark its unit as done. Without this a
    transport failure is indistinguishable from a completed unit: the retry pass
    skips it, the unit never gets scored, and the run reports finished while
    those cells are silently missing from the analysis.

    A unit that has BOTH an error row and a success row is done — the success row
    puts the key in the set regardless of the failed attempt beside it.
    """
    done: set = set()
    for rec in read_jsonl(path):
        try:
            k = keyfn(rec)
        except (KeyError, TypeError):
            continue
        if skip_errored and rec.get("error"):
            continue
        done.add(k)
    return done


def dedupe_records(rows: list[dict], keyfn) -> tuple[list[dict], int]:
    """Collapse rows to one per natural key, deterministically.

    Rule (fixed, reproducible, never 'whichever finished last'):
      1. group by natural key, preserving file order;
      2. prefer a record with no `error`;
      3. among those, take the FIRST in file order.

    Returns (kept_rows_in_first_appearance_order, n_dropped).
    """
    groups: dict = {}
    order: list = []
    for r in rows:
        try:
            k = keyfn(r)
        except (KeyError, TypeError):
            k = ("__unkeyable__", len(order))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    kept = []
    for k in order:
        g = groups[k]
        clean = [r for r in g if not r.get("error")]
        kept.append(clean[0] if clean else g[0])
    return kept, len(rows) - len(kept)


# Natural keys for every artifact C owns. Single source of truth, imported by
# analyze.py and scripts/dedupe_raw.py so the two can never disagree.
NATURAL_KEYS = {
    "normalized.jsonl": lambda r: (r["run_id"],),
    "rubric.jsonl": lambda r: (r["run_id"], r["judge_id"], r.get("input_variant")),
    "pairwise.jsonl": lambda r: (r["case_id"], tuple(r["pair"]),
                                 tuple(r["presented_order"]), r["judge_id"]),
    "ground_truth_scores.jsonl": lambda r: (r["run_id"],),
}


@contextlib.contextmanager
def output_lock(outdir: Path, mode: str, force: bool = False):
    """Refuse to start when another judging process owns this output directory.

    The duplicate-record incident was caused by two judging processes appending
    to the same files concurrently: both enumerated the same units, and the
    second was served from the content-hash cache, so the duplicates looked like
    real independent judgements. Nothing downstream can distinguish that after
    the fact, so it is prevented here rather than cleaned up later.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    lock = outdir / ".judging.lock"
    if lock.exists() and not force:
        try:
            info = json.loads(lock.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            info = {}
        age = time.time() - float(info.get("started") or 0)
        raise SystemExit(
            f"[judge] REFUSING TO START: {lock} exists.\n"
            f"        Another judging process appears to own this directory:\n"
            f"          pid={info.get('pid')} mode={info.get('mode')} "
            f"age={fmt_hms(age)}\n"
            f"        Two concurrent writers produce duplicate records that are\n"
            f"        indistinguishable from real judgements after the fact.\n"
            f"        If that process is genuinely dead, delete the lock file or\n"
            f"        re-run with --force.")
    lock.write_text(json.dumps(
        {"pid": os.getpid(), "mode": mode, "started": time.time()}), encoding="utf-8")
    try:
        yield
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


# ----------------------------------------------------------------- cost est

def _measured(tag_prefix: str, field: str, scale: float = 1.0) -> float | None:
    """Mean of `field` over past uncached, NON-MOCK calls tagged `tag_prefix`.

    Mock calls are excluded unconditionally. They cost $0 and return in ~5ms, so
    including them silently drags a projection toward zero — which is exactly
    the direction that would make a 20-hour run look affordable. Returns None
    when nothing real has been measured, so callers print 'unmeasured' rather
    than a fabricated number.
    """
    cfg = load_config()
    log = resolve(cfg["paths"]["raw"], "calls.jsonl")
    if not log.exists():
        return None
    tot, n = 0.0, 0
    for rec in read_jsonl(log):
        if rec.get("cached") or rec.get("provider") == "mock":
            continue
        if not str(rec.get("tag") or "").startswith(tag_prefix):
            continue
        tot += float(rec.get(field) or 0.0)
        n += 1
    return (tot / n * scale) if n else None


def measured_mean_cost(tag_prefix: str) -> float | None:
    """Mean subscription-equivalent USD per real call for this mode."""
    return _measured(tag_prefix, "cost_usd")


# --------------------------------------------------------------- arg helper

def add_common_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--provider", default=None,
                    help="override provider.kind (use 'mock' for verification)")
    ap.add_argument("--runs", default=None,
                    help="path to runs.jsonl (default: results/raw/runs.jsonl)")
    ap.add_argument("--cases", default=None,
                    help="directory of case files (default: paths.cases)")
    ap.add_argument("--outdir", default=None,
                    help="directory for output JSONL (default: paths.raw)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print projected call count and cost, make no calls")
    ap.add_argument("--limit", type=int, default=None,
                    help="cap the number of work units (smoke testing)")
    ap.add_argument("--concurrency", type=int, default=None,
                    help="parallel workers within a mode "
                         "(default: run.concurrency from config.yaml)")
    ap.add_argument("--force", action="store_true",
                    help="ignore a stale .judging.lock in the output directory")


# ---------------------------------------------------------------- concurrency

_print_lock = threading.Lock()


def say(msg: str = "") -> None:
    with _print_lock:
        print(msg, flush=True)


def concurrency_from(cfg: dict[str, Any], override: int | None) -> int:
    """CLI flag wins, else run.concurrency from config. Never below 1."""
    if override is not None:
        return max(1, int(override))
    return max(1, int(cfg.get("run", {}).get("concurrency", 5)))


def measured_mean_latency(tag_prefix: str) -> float | None:
    """Mean seconds per real call for this mode, for wall-clock projection."""
    return _measured(tag_prefix, "latency_ms", scale=1.0 / 1000.0)


def fmt_hms(seconds: float) -> str:
    s = int(max(0.0, seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}h{m:02d}m" if h else (f"{m}m{sec:02d}s" if m else f"{sec}s")


def run_pool(units: list, *, work, error_record, label, out_path,
             concurrency: int, mode: str, quiet: bool = False) -> dict[str, Any]:
    """Run independent work units through a thread pool, exactly like harness.runner.

    Contract, matching the runner:
      - `work(unit) -> record` performs the model call and returns a record.
      - a per-unit exception NEVER kills the pool: it is caught, converted via
        `error_record(unit, msg)`, written, and the pool continues.
      - AuthError / BudgetExceeded halt the run: remaining units are cancelled
        WITHOUT writing a record, so a resume picks them up untouched.
      - every record is appended via harness.io.append_jsonl, which locks per
        path, so concurrent appends stay line-atomic and no line is torn.
      - one progress line per completed unit.

    Resume safety: callers compute their `done` set and build `units` BEFORE
    calling this. No dedup state is shared between workers, so there is nothing
    mutable to guard — the only shared state here is the counter dict, which is
    under _print_lock.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from harness.model_client import AuthError, BudgetExceeded

    total = len(units)
    counters = {"done": 0, "ok": 0, "fail": 0, "cancelled": 0}
    halt: dict[str, str] = {}
    stop = threading.Event()
    t_start = time.time()

    def one(unit) -> None:
        if stop.is_set():
            with _print_lock:
                counters["cancelled"] += 1
            return
        t0 = time.time()
        lab = label(unit)
        status = "ok"
        rec: dict[str, Any] | None = None
        try:
            rec = work(unit)
            if rec.get("error"):
                status = "FAIL"
        except AuthError as exc:
            halt.setdefault("auth", str(exc))
            stop.set()
            with _print_lock:
                counters["cancelled"] += 1
            return
        except BudgetExceeded as exc:
            halt.setdefault("budget", str(exc))
            stop.set()
            with _print_lock:
                counters["cancelled"] += 1
            return
        except Exception as exc:  # one broken unit must not kill the pool
            rec = error_record(unit, f"{type(exc).__name__}: {exc}")
            status = "FAIL"
        try:
            append_jsonl(out_path, rec)
        except Exception as exc:  # pragma: no cover - disk failure
            say(f"[{mode}] FAILED TO WRITE {lab}: {exc}")
        with _print_lock:
            counters["done"] += 1
            counters["ok" if status == "ok" else "fail"] += 1
            i = counters["done"]
            if not quiet:
                print(f"[{i}/{total}] {mode} {lab} {status} "
                      f"${float(rec.get('cost_usd') or 0.0):.3f} "
                      f"{time.time() - t0:.1f}s", flush=True)

    try:
        with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
            futures = [pool.submit(one, u) for u in units]
            for f in as_completed(futures):
                f.result()
    except KeyboardInterrupt:
        stop.set()
        say(f"[{mode}] interrupted -- draining in-flight units. "
            f"Re-run the same command to resume.")

    counters["wall_s"] = round(time.time() - t_start, 1)
    counters["halt"] = halt
    return counters


def halt_error(halt: dict[str, str]):
    """Rebuild the halting exception after a pool drains, so callers keep the
    same auth/budget exit codes they had when the work was serial."""
    from harness.model_client import AuthError, BudgetExceeded
    if "auth" in halt:
        return AuthError(halt["auth"])
    return BudgetExceeded(halt.get("budget", "budget exceeded"))


def print_eta(mode: str, n_calls: int, concurrency: int) -> None:
    """Wall-clock projection from measured latency. Prints 'unmeasured' rather
    than a guess when nothing comparable has been timed yet."""
    lat = measured_mean_latency(mode)
    if not lat or n_calls <= 0:
        print(f"[{mode}] projected wall : unmeasured "
              f"(concurrency {concurrency})")
        return
    serial = n_calls * lat
    print(f"[{mode}] projected wall : {fmt_hms(serial / max(1, concurrency))} "
          f"at concurrency {concurrency} "
          f"(serial {fmt_hms(serial)}; measured p-mean {lat:.1f}s/call)")
