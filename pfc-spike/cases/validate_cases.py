"""Validate the pfc-spike case set.

Run:
    .venv\\Scripts\\python.exe cases\\validate_cases.py

Checks structural integrity of cases/*.json and cases/ground_truth/*.json and
prints a PASS/FAIL table. Exit code 0 iff every check passes.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

CASES_DIR = pathlib.Path(__file__).resolve().parent
GT_DIR = CASES_DIR / "ground_truth"

ID_RE = re.compile(r"^[SMH]0[1-6]$")
TIERS = ("S", "M", "H")

GT_KEYS = ("outcome", "key_insight", "ground_truth", "mutation_log")

CASE_REQUIRED = (
    "id",
    "tier",
    "domain",
    "case_text",
    "trap_type",
    "contamination_risk_note",
    "created_by",
    "seed",
)
# trap_type is allowed to be null, so it is excluded from the non-empty check.
CASE_NONEMPTY = tuple(k for k in CASE_REQUIRED if k != "trap_type")

GT_REQUIRED_TOP = ("id", "ground_truth", "source_kind", "mutation_log")
GT_REQUIRED_INNER = (
    "outcome",
    "key_insight",
    "correct_framing",
    "wrong_framing",
    "decision_quality_notes",
    "avoidance_test",
)

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), detail))
    return bool(ok)


def walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_keys(v)


# --- load ------------------------------------------------------------------
case_paths = sorted(p for p in CASES_DIR.glob("*.json") if p.name != "MANIFEST.json")
gt_paths = sorted(GT_DIR.glob("*.json"))

cases: dict[str, dict] = {}
gts: dict[str, dict] = {}
parse_errors: list[str] = []

for p in case_paths:
    try:
        cases[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        parse_errors.append(f"{p.name}: {e}")
for p in gt_paths:
    try:
        gts[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        parse_errors.append(f"ground_truth/{p.name}: {e}")

check("6. all JSON parses", not parse_errors, "; ".join(parse_errors))

# --- 1. counts, tiers, id format ------------------------------------------
check("1a. 18 case files exist", len(case_paths) == 18, f"found {len(case_paths)}")

bad_ids = [i for i in cases if not ID_RE.match(i)]
check("1b. ids match ^[SMH]0[1-6]$", not bad_ids, f"bad: {bad_ids}")

by_tier = {t: sorted(i for i in cases if cases[i].get("tier") == t) for t in TIERS}
tier_counts_ok = all(len(by_tier[t]) == 6 for t in TIERS)
check(
    "1c. 6 cases per tier",
    tier_counts_ok,
    ", ".join(f"{t}={len(by_tier[t])}" for t in TIERS),
)

id_tier_mismatch = [i for i, c in cases.items() if i[0] != c.get("tier")]
check("1d. id prefix matches tier field", not id_tier_mismatch, f"{id_tier_mismatch}")

# --- 2. pairing ------------------------------------------------------------
missing_gt = sorted(set(cases) - set(gts))
orphan_gt = sorted(set(gts) - set(cases))
check("2a. every case has a ground_truth", not missing_gt, f"missing: {missing_gt}")
check("2b. every ground_truth has a case", not orphan_gt, f"orphans: {orphan_gt}")

gt_id_mismatch = [i for i, g in gts.items() if g.get("id") != i]
check("2c. ground_truth id field matches filename", not gt_id_mismatch, f"{gt_id_mismatch}")

# --- 3. no ground-truth leakage into case files ---------------------------
leak_keys: list[str] = []
leak_text: list[str] = []
for i, c in cases.items():
    present = sorted(set(walk_keys(c)) & set(GT_KEYS))
    if present:
        leak_keys.append(f"{i}:{present}")
    raw = (CASES_DIR / f"{i}.json").read_text(encoding="utf-8").lower()
    hits = sorted(k for k in GT_KEYS if k in raw)
    if hits:
        leak_text.append(f"{i}:{hits}")
check("3a. no ground-truth keys in case files", not leak_keys, "; ".join(leak_keys))
check(
    "3b. no ground-truth key strings anywhere in case files",
    not leak_text,
    "; ".join(leak_text),
)

# --- 4. word count ---------------------------------------------------------
wc = {i: len(str(c.get("case_text", "")).split()) for i, c in cases.items()}
out_of_range = {i: n for i, n in wc.items() if not (250 <= n <= 450)}
check(
    "4. case_text word count in [250,450]",
    not out_of_range,
    f"out of range: {out_of_range}" if out_of_range else f"min={min(wc.values())} max={max(wc.values())}",
)

# --- 5. tier H trap coverage ----------------------------------------------
h_traps = [cases[i].get("trap_type") for i in by_tier["H"]]
n_fp = h_traps.count("false_precision")
n_bi = h_traps.count("buy_information")
check("5a. tier H has >=2 false_precision", n_fp >= 2, f"n={n_fp}")
check("5b. tier H has >=1 buy_information", n_bi >= 1, f"n={n_bi}")

s_m_traps = [i for i in by_tier["S"] if cases[i].get("trap_type") is not None]
check(
    "5c. tier S carries no trap_type (over-structuring control)",
    not s_m_traps,
    f"{s_m_traps}",
)

# --- 6. required fields present and non-empty ------------------------------
field_problems: list[str] = []
for i, c in sorted(cases.items()):
    for k in CASE_REQUIRED:
        if k not in c:
            field_problems.append(f"{i}: missing {k}")
    for k in CASE_NONEMPTY:
        v = c.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            field_problems.append(f"{i}: empty {k}")
    if not isinstance(c.get("seed"), int):
        field_problems.append(f"{i}: seed not an int")
check("6a. case required fields present and non-empty", not field_problems, "; ".join(field_problems[:6]))

gt_problems: list[str] = []
for i, g in sorted(gts.items()):
    for k in GT_REQUIRED_TOP:
        if k not in g:
            gt_problems.append(f"{i}: missing {k}")
    inner = g.get("ground_truth", {})
    if not isinstance(inner, dict):
        gt_problems.append(f"{i}: ground_truth not an object")
        continue
    for k in GT_REQUIRED_INNER:
        v = inner.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            gt_problems.append(f"{i}: empty ground_truth.{k}")
    for k in ("source_kind", "mutation_log"):
        v = g.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            gt_problems.append(f"{i}: empty {k}")
check("6b. ground_truth required fields present and non-empty", not gt_problems, "; ".join(gt_problems[:6]))

seeds = [c.get("seed") for c in cases.values()]
check("6c. seeds are distinct", len(set(seeds)) == len(seeds), f"{len(set(seeds))} distinct")

# --- 7. domain variety -----------------------------------------------------
domains = {str(c.get("domain", "")).strip().lower() for c in cases.values()}
check("7. >=12 distinct domains", len(domains) >= 12, f"n={len(domains)}")

# --- manifest consistency (bonus) -----------------------------------------
man_path = CASES_DIR / "MANIFEST.json"
if man_path.exists():
    man = json.loads(man_path.read_text(encoding="utf-8"))
    ok = (
        man.get("n_cases") == len(cases)
        and all(sorted(man.get("tiers", {}).get(t, [])) == by_tier[t] for t in TIERS)
        and sorted(man.get("trap_coverage", {}).get("false_precision", []))
        == sorted(i for i in cases if cases[i].get("trap_type") == "false_precision")
        and sorted(man.get("trap_coverage", {}).get("buy_information", []))
        == sorted(i for i in cases if cases[i].get("trap_type") == "buy_information")
    )
    check("8. MANIFEST.json consistent with case files", ok)
else:
    check("8. MANIFEST.json consistent with case files", False, "MANIFEST.json missing")

# --- report ----------------------------------------------------------------
width = max(len(n) for n, _, _ in results)
print()
print(f"{'CHECK'.ljust(width)}  RESULT  DETAIL")
print("-" * (width + 40))
for name, ok, detail in results:
    print(f"{name.ljust(width)}  {'PASS' if ok else 'FAIL':6}  {detail}")
print("-" * (width + 40))
failed = [n for n, ok, _ in results if not ok]
print(f"{len(results) - len(failed)}/{len(results)} checks passed")
if failed:
    print("FAILED:", ", ".join(failed))

print()
print("case_text word counts:", ", ".join(f"{i}={wc[i]}" for i in sorted(wc)))
print("tier H trap types:", ", ".join(f"{i}={cases[i].get('trap_type')}" for i in by_tier["H"]))

sys.exit(1 if failed else 0)
