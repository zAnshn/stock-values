"""Assert every runs.jsonl record against SCHEMAS.md S3 before Subagent C reads it.

    python scripts/validate_runs.py [path/to/runs.jsonl]

runs.jsonl is the handoff between the condition harness and the judging harness. If a
record is malformed, C discovers it hours into a judged run, on partial data, and the
cheapest fix is a rerun. So it is checked here, mechanically, first.

Checks, per record:
  * every top-level key present, with the right type
  * run_id is 16 hex and matches sha256(case_id|condition|sample_idx|model|prompt_version)
  * tier in S/M/H, condition in C0..C4, sample_idx a non-negative int
  * error is a string or null; a clean record has a non-empty final_output, and an
    errored record has final_output == "" (SCHEMAS S3)
  * meta carries all eight schema keys, present-or-null, right type when non-null
  * C0's meta is all-null -- C0 has no mechanism to report
  * trace non-empty for C1-C4 on any record that did not error, and every trace entry
    carries the seven keys with the right types
  * no duplicate (case_id, condition, sample_idx) among clean records

Exit 0 on PASS, 1 on FAIL.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from harness.io import read_jsonl, resolve  # noqa: E402
from harness.runner import compute_run_id  # noqa: E402

CONDITIONS = {"C0", "C1", "C2", "C3", "C4"}
TIERS = {"S", "M", "H"}

TOP_LEVEL: dict[str, type | tuple[type, ...]] = {
    "run_id": str, "case_id": str, "tier": str, "condition": str,
    "sample_idx": int, "model": str, "prompt_version": str,
    "final_output": str, "n_calls": int, "cost_usd": (int, float),
    "latency_ms": int, "meta": dict, "trace": list,
}

META_SPEC: dict[str, type | tuple[type, ...]] = {
    "forced_commit": bool,
    "n_candidate_frameworks": int,
    "chosen_framework_name": str,
    "margin_over_runner_up": (int, float),
    "n_rounds": int,
    "critique_outcome": str,
    "uncertainty_class": str,
    "framework_revised": bool,
}

TRACE_SPEC: dict[str, type | tuple[type, ...]] = {
    "step": str, "model": str, "prompt": str, "response": str,
    "cost_usd": (int, float), "latency_ms": int, "cached": bool,
}

CRITIQUE_VALUES = {"defended", "repaired", "switched"}
UNCERTAINTY_VALUES = {"expected", "unexpected"}


def validate(path: Path) -> tuple[int, list[str]]:
    records = read_jsonl(path)
    problems: list[str] = []
    seen: dict[tuple[str, str, int], int] = {}

    for i, rec in enumerate(records, 1):
        where = f"line {i}"
        rid = rec.get("run_id")
        if isinstance(rid, str):
            where = f"line {i} ({rec.get('case_id')}/{rec.get('condition')}/"\
                    f"s{rec.get('sample_idx')})"

        for key, typ in TOP_LEVEL.items():
            if key not in rec:
                problems.append(f"{where}: missing key '{key}'")
            elif not isinstance(rec[key], typ) or isinstance(rec[key], bool) and typ is int:
                problems.append(
                    f"{where}: '{key}' is {type(rec[key]).__name__}, expected "
                    f"{getattr(typ, '__name__', typ)}")
        if "error" not in rec:
            problems.append(f"{where}: missing key 'error'")
        elif rec["error"] is not None and not isinstance(rec["error"], str):
            problems.append(f"{where}: 'error' must be a string or null")

        cond = rec.get("condition")
        if cond not in CONDITIONS:
            problems.append(f"{where}: condition {cond!r} not in C0..C4")
        if rec.get("tier") not in TIERS:
            problems.append(f"{where}: tier {rec.get('tier')!r} not in S/M/H")
        if not isinstance(rec.get("sample_idx"), int) or rec.get("sample_idx", -1) < 0:
            problems.append(f"{where}: sample_idx must be a non-negative int")

        # run_id identity
        if isinstance(rid, str):
            if len(rid) != 16 or any(c not in "0123456789abcdef" for c in rid):
                problems.append(f"{where}: run_id {rid!r} is not 16 lowercase hex")
            else:
                expect = compute_run_id(
                    str(rec.get("case_id")), str(cond), int(rec.get("sample_idx", 0)),
                    str(rec.get("model")), str(rec.get("prompt_version")))
                if expect != rid:
                    problems.append(
                        f"{where}: run_id {rid} does not match recomputed {expect}")

        # error / final_output coupling
        errored = bool(rec.get("error"))
        fo = rec.get("final_output")
        if errored and fo != "":
            problems.append(f"{where}: errored record must have final_output == \"\"")
        if not errored and isinstance(fo, str) and not fo.strip():
            problems.append(f"{where}: clean record has an empty final_output")

        # meta
        meta = rec.get("meta")
        if isinstance(meta, dict):
            for key, typ in META_SPEC.items():
                if key not in meta:
                    problems.append(f"{where}: meta missing key '{key}'")
                    continue
                v = meta[key]
                if v is None:
                    continue
                if typ is bool and not isinstance(v, bool):
                    problems.append(f"{where}: meta.{key} must be bool or null")
                elif typ is not bool and isinstance(v, bool):
                    problems.append(f"{where}: meta.{key} must not be a bool")
                elif not isinstance(v, typ):
                    problems.append(
                        f"{where}: meta.{key} is {type(v).__name__}, expected "
                        f"{getattr(typ, '__name__', typ)} or null")
            co = meta.get("critique_outcome")
            if co is not None and co not in CRITIQUE_VALUES:
                problems.append(f"{where}: meta.critique_outcome {co!r} not in "
                                f"{sorted(CRITIQUE_VALUES)}")
            uc = meta.get("uncertainty_class")
            if uc is not None and uc not in UNCERTAINTY_VALUES:
                problems.append(f"{where}: meta.uncertainty_class {uc!r} not in "
                                f"{sorted(UNCERTAINTY_VALUES)}")
            if cond == "C0":
                non_null = [k for k in META_SPEC if meta.get(k) is not None]
                if non_null:
                    problems.append(
                        f"{where}: C0 meta must be all-null, got {non_null}")

        # trace
        trace = rec.get("trace")
        if isinstance(trace, list):
            if not errored and cond in {"C1", "C2", "C3", "C4"} and not trace:
                problems.append(f"{where}: {cond} must have a non-empty trace")
            if not errored and cond == "C0" and not trace:
                problems.append(f"{where}: C0 made a call, so trace cannot be empty")
            for j, entry in enumerate(trace, 1):
                if not isinstance(entry, dict):
                    problems.append(f"{where}: trace[{j}] is not an object")
                    continue
                for key, typ in TRACE_SPEC.items():
                    if key not in entry:
                        problems.append(f"{where}: trace[{j}] missing '{key}'")
                    elif typ is bool and not isinstance(entry[key], bool):
                        problems.append(f"{where}: trace[{j}].{key} must be bool")
                    elif typ is not bool and not isinstance(entry[key], typ):
                        problems.append(
                            f"{where}: trace[{j}].{key} is "
                            f"{type(entry[key]).__name__}, expected "
                            f"{getattr(typ, '__name__', typ)}")
                if "system" not in entry:
                    problems.append(f"{where}: trace[{j}] missing 'system'")
            n = rec.get("n_calls")
            if isinstance(n, int) and n != len(trace):
                problems.append(
                    f"{where}: n_calls={n} but trace has {len(trace)} entries")

        # duplicates
        key = (str(rec.get("case_id")), str(cond), int(rec.get("sample_idx", 0)))
        if not errored:
            seen[key] = seen.get(key, 0) + 1

    for key, count in seen.items():
        if count > 1:
            problems.append(
                f"duplicate clean records for {key[0]}/{key[1]}/s{key[2]}: {count}")

    return len(records), problems


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else resolve(
        "results/raw", "runs.jsonl")
    if not path.exists():
        print(f"FAIL  {path} does not exist")
        return 1
    n, problems = validate(path)

    by_cond: dict[str, int] = {}
    errored = 0
    for rec in read_jsonl(path):
        by_cond[str(rec.get("condition"))] = by_cond.get(
            str(rec.get("condition")), 0) + 1
        if rec.get("error"):
            errored += 1

    print(f"file      : {path}")
    print(f"records   : {n}  ({errored} carrying an error)")
    print(f"by cond   : " + ", ".join(f"{k}={v}" for k, v in sorted(by_cond.items())))
    print(f"problems  : {len(problems)}")
    print("-" * 72)
    if problems:
        for p in problems[:60]:
            print(f"FAIL  {p}")
        if len(problems) > 60:
            print(f"...   and {len(problems) - 60} more")
        print("-" * 72)
        print("RESULT: FAIL -- runs.jsonl does not satisfy SCHEMAS.md S3.")
        return 1
    print("PASS  all records satisfy SCHEMAS.md S3 "
          "(keys, types, run_id identity, meta present-or-null, trace integrity)")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
