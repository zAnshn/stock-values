"""Shared IO helpers. Orchestrator-owned; imported by conditions/ and judge/ alike.

Deliberately dependency-light: pyyaml is the only third-party import in the repo.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Iterator

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

_write_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(path: Path) -> threading.Lock:
    key = str(path.resolve())
    with _locks_guard:
        if key not in _write_locks:
            _write_locks[key] = threading.Lock()
        return _write_locks[key]


def load_env(path: str | Path | None = None) -> None:
    """Load repo-root .env into os.environ without overriding real env vars.

    Carries CLAUDE_CODE_OAUTH_TOKEN to spawned `claude -p` subprocesses. The file
    is gitignored; never log its values.
    """
    p = Path(path) if path else REPO_ROOT / ".env"
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        # Paste-wrapped secrets pick up stray whitespace; tokens never contain it.
        if k.endswith("TOKEN") or k.endswith("KEY"):
            v = "".join(v.split())
        os.environ.setdefault(k, v)


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else REPO_ROOT / "config.yaml"
    with open(p, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def append_jsonl(path: str | Path, record: dict[str, Any]) -> None:
    """Append one record. Thread-safe within a process; line-atomic across them."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, default=str) + "\n"
    with _lock_for(p):
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    with open(p, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:  # tolerate a torn final line
                print(f"[io] skipping malformed {p.name}:{lineno}: {exc}")
    return out


def iter_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    for rec in read_jsonl(path):
        yield rec


def load_cases(cases_dir: str | Path, tiers: list[str] | None = None) -> list[dict[str, Any]]:
    """Load case files. Never touches cases/ground_truth/ — see DESIGN §4."""
    d = Path(cases_dir)
    cases: list[dict[str, Any]] = []
    for f in sorted(d.glob("*.json")):
        if f.parent.name == "ground_truth":
            continue
        if f.name in {"MANIFEST.json"}:
            continue
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"[io] malformed case file {f}: {exc}")
        if "id" not in c or "case_text" not in c:
            continue
        if tiers and c.get("tier") not in tiers:
            continue
        cases.append(c)
    return cases


def resolve(*parts: str) -> Path:
    return REPO_ROOT.joinpath(*parts)
