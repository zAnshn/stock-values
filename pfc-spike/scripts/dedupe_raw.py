"""Rewrite the four judging artifacts to one record per natural key.

    python -m scripts.dedupe_raw [--indir results/raw] [--dry-run] [--yes]

Why this exists: judging output files are APPEND-only, and a re-run (or, as
happened once, two judging processes owning the same directory at the same time)
appends a second record for a unit that was already scored. Most of those second
records are served from the content-hash cache, so they are near-identical to the
first and are indistinguishable from genuine independent judgements after the
fact. Left in place they inflate every n and falsely narrow every confidence
interval.

Dedup rule -- fixed, deterministic, reproducible:
  1. group rows by their natural key, in file order;
  2. prefer a row with no `error`;
  3. among those, keep the FIRST in file order.

Never "whichever finished last": that would make the analysis depend on thread
scheduling. Originals are backed up with a UTC timestamp before anything is
rewritten; nothing is deleted.

`judge/analyze.py` applies the same rule at read time, so running this script is
about making the stored artifacts honest, not about making the analysis correct.
Both use judge._common.NATURAL_KEYS so they cannot drift apart.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

from harness.io import load_config, read_jsonl, resolve

from judge._common import NATURAL_KEYS, dedupe_records


def dedupe_file(path: Path, keyfn, *, dry_run: bool, stamp: str) -> dict:
    if not path.exists():
        return {"file": path.name, "status": "missing", "rows_read": 0,
                "kept": 0, "dropped": 0}
    rows = read_jsonl(path)
    kept, dropped = dedupe_records(rows, keyfn)

    n_err_rows = sum(1 for r in rows if r.get("error"))
    n_err_kept = sum(1 for r in kept if r.get("error"))
    res = {
        "file": path.name, "rows_read": len(rows), "kept": len(kept),
        "dropped": dropped,
        "error_rows_before": n_err_rows, "error_rows_after": n_err_kept,
        "error_rows_superseded_by_a_clean_retry": n_err_rows - n_err_kept,
        "status": "unchanged" if dropped == 0 else ("would rewrite" if dry_run
                                                    else "rewritten"),
    }
    if dropped == 0 or dry_run:
        return res

    backup = path.with_name(f"{path.stem}.{stamp}.bak{path.suffix}")
    shutil.copy2(path, backup)
    res["backup"] = backup.name

    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in kept:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    tmp.replace(path)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.dedupe_raw")
    ap.add_argument("--indir", default=None,
                    help="directory holding the judging JSONL (default: paths.raw)")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would be dropped, rewrite nothing")
    args = ap.parse_args(argv)

    cfg = load_config()
    indir = Path(args.indir) if args.indir else resolve(cfg["paths"]["raw"])
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())

    print(f"[dedupe] directory : {indir}")
    print(f"[dedupe] mode      : {'DRY RUN (no writes)' if args.dry_run else 'rewrite'}")
    print(f"[dedupe] rule      : group by natural key -> prefer non-error -> "
          f"first in file order")
    print()
    hdr = (f"{'file':<28}{'read':>7}{'kept':>7}{'dropped':>9}"
           f"{'err_before':>12}{'err_after':>11}  status")
    print(hdr)
    print("-" * len(hdr))

    total_dropped = 0
    results = []
    for fname, keyfn in NATURAL_KEYS.items():
        r = dedupe_file(indir / fname, keyfn, dry_run=args.dry_run, stamp=stamp)
        results.append(r)
        total_dropped += r.get("dropped", 0)
        print(f"{r['file']:<28}{r.get('rows_read', 0):>7}{r.get('kept', 0):>7}"
              f"{r.get('dropped', 0):>9}{r.get('error_rows_before', 0):>12}"
              f"{r.get('error_rows_after', 0):>11}  {r['status']}")

    print()
    print(f"[dedupe] total rows dropped: {total_dropped}")
    superseded = sum(r.get("error_rows_superseded_by_a_clean_retry", 0)
                     for r in results)
    if superseded:
        print(f"[dedupe] error rows superseded by a clean retry of the same unit: "
              f"{superseded}")
    remaining = sum(r.get("error_rows_after", 0) for r in results)
    if remaining:
        print(f"[dedupe] units still carrying an error and needing a retry: "
              f"{remaining}")
        print(f"[dedupe]   re-run the relevant mode; resume treats an error row "
              f"as NOT done, so only those units are re-attempted.")
    if not args.dry_run and total_dropped:
        print(f"[dedupe] originals backed up as *.{stamp}.bak.jsonl "
              f"(nothing deleted)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
