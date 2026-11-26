"""Mechanical proof that the condition pipeline cannot see the stored outcomes.

Instructions to a subagent are not evidence of isolation (DESIGN.md S4). This script
is the evidence. It fails the run, loudly, on any of:

  1. `conditions/**` referencing the stored-outcome path in any way at all, including
     in comments. Zero tolerance: that tree is written against the ex-ante case files
     and has no legitimate reason to name the outcome store.
  2. `harness/**` referencing it in executable code. Comments and docstrings are
     allowed because they cannot open a file; so is the one shape of executable
     reference that *prevents* access -- a guard whose entire body is
     continue/pass/return/raise, e.g. `if f.parent.name == "...": continue`.
     Every allowance is printed with file and line so a reviewer can see exactly what
     was permitted rather than trusting a silent pass.
  3. Any `cases/*.json` carrying outcome keys at any depth.
  4. A case file with no counterpart in the outcome store, or the reverse.

Note on check 4: this script lists the outcome directory to compare **file stems
only**. It never opens a file there and must never be changed to. The stems are case
IDs, which the ex-ante case files already publish, so the comparison leaks nothing.

Exit 0 on PASS, 1 on FAIL.
"""
from __future__ import annotations

import ast
import io
import json
import sys
import tokenize
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# The token this whole experiment's validity hangs on. Assembled, not written whole,
# so that this file scanning itself or being grepped does not produce false positives
# in the trees it guards.
TOKEN = "ground" + "_truth"

SCANNED_TREES = ("conditions", "harness")
STRICT_TREES = ("conditions",)  # no exemptions at all, not even comments

OUTCOME_KEYS = ("outcome", "key_insight", TOKEN, "mutation_log",
                "correct_framing", "wrong_framing")

SKIP_DIRS = {"__pycache__", ".venv", ".git", ".pytest_cache"}


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []
        self.failed = False

    def add(self, status: str, check: str, detail: str = "") -> None:
        self.rows.append((status, check, detail))
        if status == "FAIL":
            self.failed = True

    def render(self) -> None:
        w = max((len(r[1]) for r in self.rows), default=10) + 2
        print("=" * (w + 60))
        print(f"{'':6}{'check':<{w}}detail")
        print("-" * (w + 60))
        for status, check, detail in self.rows:
            print(f"{status:<6}{check:<{w}}{detail}")
        print("=" * (w + 60))


def iter_files(tree: str):
    root = REPO_ROOT / tree
    if not root.exists():
        return
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix in {".pyc", ".pyo"}:
            continue
        yield p


def _docstring_lines(tree: ast.AST) -> set[int]:
    """Line numbers of every docstring node, which cannot open anything."""
    out: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None)
        if not body:
            continue
        first = body[0]
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            for ln in range(first.lineno, (first.end_lineno or first.lineno) + 1):
                out.add(ln)
    return out


def _guard_exempt_lines(tree: ast.AST) -> set[int]:
    """Lines of `if <...token...>: <continue|pass|return|raise>` -- access preventers."""
    out: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        if len(node.body) != 1 or node.orelse:
            continue
        if not isinstance(node.body[0], (ast.Continue, ast.Pass, ast.Return, ast.Raise)):
            continue
        mentions = any(
            isinstance(n, ast.Constant) and isinstance(n.value, str)
            and TOKEN in n.value
            for n in ast.walk(node.test))
        if not mentions:
            continue
        for ln in range(node.test.lineno, (node.test.end_lineno or node.test.lineno) + 1):
            out.add(ln)
    return out


def _comment_lines(src: str) -> set[int]:
    out: set[int] = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT and TOKEN in tok.string:
                out.add(tok.start[0])
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


def check_trees(rep: Report) -> None:
    for tree in SCANNED_TREES:
        strict = tree in STRICT_TREES
        violations: list[str] = []
        allowances: list[str] = []
        n_files = 0
        for path in iter_files(tree):
            n_files += 1
            try:
                src = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if TOKEN not in src:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()

            if path.suffix != ".py":
                for i, line in enumerate(src.splitlines(), 1):
                    if TOKEN in line:
                        violations.append(f"{rel}:{i} (non-python file)")
                continue

            hits = {i for i, line in enumerate(src.splitlines(), 1) if TOKEN in line}
            if strict:
                violations.extend(f"{rel}:{i}" for i in sorted(hits))
                continue
            try:
                parsed = ast.parse(src)
            except SyntaxError as exc:
                violations.append(f"{rel}: unparseable ({exc})")
                continue
            doc = _docstring_lines(parsed)
            guard = _guard_exempt_lines(parsed)
            comments = _comment_lines(src)
            for ln in sorted(hits):
                if ln in comments:
                    allowances.append(f"{rel}:{ln} comment")
                elif ln in doc:
                    allowances.append(f"{rel}:{ln} docstring")
                elif ln in guard:
                    allowances.append(f"{rel}:{ln} exclusion guard")
                else:
                    violations.append(f"{rel}:{ln} executable reference")

        label = f"{tree}/ free of outcome-store references"
        if violations:
            rep.add("FAIL", label, "; ".join(violations[:6]))
        else:
            note = f"{n_files} files scanned"
            if allowances:
                note += f"; allowed: {', '.join(allowances)}"
            rep.add("PASS", label, note)


def _keys_at_any_depth(obj) -> set[str]:
    found: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            found.add(str(k))
            found |= _keys_at_any_depth(v)
    elif isinstance(obj, list):
        for v in obj:
            found |= _keys_at_any_depth(v)
    return found


def check_case_files(rep: Report) -> list[str]:
    cases_dir = REPO_ROOT / "cases"
    if not cases_dir.exists():
        rep.add("WARN", "cases/ present", "directory does not exist yet")
        return []
    files = [p for p in sorted(cases_dir.glob("*.json")) if p.name != "MANIFEST.json"]
    if not files:
        rep.add("WARN", "cases/*.json carry no outcome keys",
                "0 case files present (Subagent A has not written them yet)")
        return []
    bad: list[str] = []
    ids: list[str] = []
    for p in files:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            bad.append(f"{p.name}: malformed ({exc})")
            continue
        ids.append(p.stem)
        keys = {k.lower() for k in _keys_at_any_depth(data)}
        leaked = sorted(keys & set(OUTCOME_KEYS))
        if leaked:
            bad.append(f"{p.name}: {', '.join(leaked)}")
    if bad:
        rep.add("FAIL", "cases/*.json carry no outcome keys", "; ".join(bad[:6]))
    else:
        rep.add("PASS", "cases/*.json carry no outcome keys",
                f"{len(files)} case files clean")
    return ids


def check_counterparts(rep: Report, case_ids: list[str]) -> None:
    """Stem-only comparison. This function must never read a file's contents."""
    store = REPO_ROOT / "cases" / TOKEN
    if not store.exists():
        rep.add("WARN", "every case has its counterpart",
                "outcome store directory does not exist yet")
        return
    store_ids = sorted(p.stem for p in store.glob("*.json")
                       if p.name != "MANIFEST.json")
    if not case_ids and not store_ids:
        rep.add("WARN", "every case has its counterpart",
                "0 cases and 0 counterparts -- nothing to compare yet")
        return
    missing_gt = sorted(set(case_ids) - set(store_ids))
    missing_case = sorted(set(store_ids) - set(case_ids))
    problems = []
    if missing_gt:
        problems.append(f"no counterpart for: {', '.join(missing_gt)}")
    if missing_case:
        problems.append(f"counterpart with no case file: {', '.join(missing_case)}")
    if problems:
        rep.add("FAIL", "every case has its counterpart", "; ".join(problems))
    else:
        rep.add("PASS", "every case has its counterpart",
                f"{len(case_ids)} pairs matched (stems only; no file was opened)")


def main() -> int:
    rep = Report()
    check_trees(rep)
    ids = check_case_files(rep)
    check_counterparts(rep, ids)
    rep.render()
    if rep.failed:
        print("RESULT: FAIL -- isolation is not proven. Do not trust results from "
              "this tree until every FAIL above is resolved.")
        return 1
    warned = any(r[0] == "WARN" for r in rep.rows)
    print("RESULT: PASS" + ("  (with warnings -- see WARN rows)" if warned else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
