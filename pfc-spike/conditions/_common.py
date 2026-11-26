"""Mechanical helpers shared by the five conditions.

This module deliberately contains **no prompt text and no reasoning logic**. Prompt
text lives in `conditions/prompts/*.md` so the ablation can be audited by diffing
prompt files; the reasoning pipeline of each rung lives in its own `cN.py` so the
ladder can be audited by diffing pipelines. What lives here is only the plumbing
that would otherwise be copy-pasted five times: prompt loading, trace bookkeeping,
and record assembly against SCHEMAS.md §3.

Transport, caching, retries and cost accounting are NOT here and never will be --
they belong to harness.model_client (SCHEMAS.md §9).
"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Iterable

from harness.model_client import CallResult, ModelClient

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"

# SCHEMAS.md §3 meta contract. Every condition emits all eight keys; keys that do
# not apply to a rung are null.
META_KEYS: tuple[str, ...] = (
    "forced_commit",
    "n_candidate_frameworks",
    "chosen_framework_name",
    "margin_over_runner_up",
    "n_rounds",
    "critique_outcome",
    "uncertainty_class",
    "framework_revised",
)

# Additive diagnostics beyond the frozen schema. Also always present, also null when
# not applicable, so a consumer can read them uniformly or ignore them entirely.
EXTRA_META_KEYS: tuple[str, ...] = (
    "candidates_distinct",
    "candidate_names",
    "uncertainty_class_pre",
    "uncertainty_class_post",
    "score_match_mode",
    "degraded_steps",
)


def empty_meta() -> dict[str, Any]:
    m: dict[str, Any] = {k: None for k in META_KEYS}
    m.update({k: None for k in EXTRA_META_KEYS})
    return m


# ------------------------------------------------------------------- prompts

_prompt_cache: dict[str, str] = {}


def load_prompt(name: str) -> str:
    """Read `conditions/prompts/<name>.md`. Cached; prompts are immutable at runtime."""
    if not name.endswith(".md"):
        name = name + ".md"
    if name in _prompt_cache:
        return _prompt_cache[name]
    p = PROMPT_DIR / name
    if not p.exists():
        raise FileNotFoundError(f"missing prompt file: {p}")
    text = p.read_text(encoding="utf-8")
    _prompt_cache[name] = text
    return text


_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def render(template: str, **values: Any) -> str:
    """Substitute {{name}} placeholders. Raises on an unfilled placeholder.

    Deliberately not str.format: prompts contain JSON braces.
    """
    def _sub(m: re.Match[str]) -> str:
        key = m.group(1)
        if key not in values:
            raise KeyError(f"prompt placeholder {{{{{key}}}}} was not provided")
        v = values[key]
        return "" if v is None else str(v)

    out = _PLACEHOLDER.sub(_sub, template)
    leftover = _PLACEHOLDER.search(out)
    if leftover:
        raise KeyError(f"unfilled prompt placeholder: {leftover.group(0)}")
    return out


def prompt(name: str, **values: Any) -> str:
    return render(load_prompt(name), **values)


# ------------------------------------------------------- system prompts

# Every call must carry an explicit system prompt. Omitting one makes the CLI load
# Claude Code's full agentic system prompt: ~35x the context cost, and the model then
# answers as a coding agent with tools rather than as a neutral analyst. Both are
# fatal to the experiment (config.yaml provider.default_system carries the measurement).
#
# Each condition owns its constructor-role system prompt as a separate file so the
# ablation stays diffable. They are byte-identical on purpose: C0 is the bar to beat,
# so if C1-C4 got a stronger persona than C0 the ladder would be measuring persona
# rather than scaffold. _check_system_drift below makes any divergence impossible to
# miss rather than silently changing what the experiment measures.

_drift_checked = False


def _check_system_drift() -> None:
    global _drift_checked
    if _drift_checked:
        return
    _drift_checked = True
    texts = {c: load_prompt(f"{c.lower()}_system") for c in
             ("C0", "C1", "C2", "C3", "C4")}
    baseline = texts["C0"]
    diverged = [c for c, t in texts.items() if t != baseline]
    if diverged:
        print(f"[conditions] WARNING constructor system prompt differs from C0 for "
              f"{','.join(diverged)}. The C0->CN delta now includes a persona change, "
              f"not only the scaffold. Intended? If not, this is a bug.")


def constructor_system(condition: str) -> str:
    """The neutral system prompt for a condition's constructor-role calls."""
    _check_system_drift()
    return load_prompt(f"{condition.lower()}_system")


# --------------------------------------------------------------- step errors


class StepFailed(RuntimeError):
    """A model call inside a condition failed after the client's own retries.

    Carries the step name so the run record says which rung of the pipeline broke.
    BudgetExceeded and AuthError are deliberately NOT wrapped in this -- they must
    reach the runner so it can halt the whole experiment.
    """

    def __init__(self, step: str, message: str):
        self.step = step
        self.message = message
        super().__init__(f"step '{step}' failed: {message}")


# ------------------------------------------------------------------ pipeline


DEFAULT_LIMITS = {
    "final_answer_words": 900,
    "final_answer_max_tokens": 2400,
    "intermediate_max_tokens": 1200,
}


class Pipeline:
    """Per-cell bookkeeping: trace, call count, cost, wall clock, output limits.

    Output limits come from config.yaml `output_limits` and are identical for every
    condition. That identity is load-bearing: judges reward length, so a condition
    allowed to write more would win on bulk rather than on decision quality. The token
    ceilings sit well above the word target on purpose -- a truncated answer is a
    data-quality artifact that reads to a judge like a bad answer.
    """

    def __init__(self, case: dict[str, Any], client: ModelClient, cfg: dict[str, Any],
                 sample_idx: int, condition: str):
        self.case = case
        self.client = client
        self.cfg = cfg
        self.sample_idx = sample_idx
        self.condition = condition
        self.case_text: str = case.get("case_text", "")
        self.case_id: str = case.get("id", "?")
        self.trace: list[dict[str, Any]] = []
        self.n_calls = 0
        self.cost_usd = 0.0
        self.degraded: list[str] = []
        limits = dict(DEFAULT_LIMITS)
        limits.update({k: v for k, v in (cfg.get("output_limits") or {}).items()
                       if k in DEFAULT_LIMITS})
        self.final_words = int(limits["final_answer_words"])
        self.final_tokens = int(limits["final_answer_max_tokens"])
        self.intermediate_tokens = int(limits["intermediate_max_tokens"])
        self._t0 = time.time()

    # -- prompts -----------------------------------------------------------

    def contract(self) -> str:
        """The universal output contract, carrying this run's word target.

        Identical text for all five conditions. For C0 it is requested and nowhere
        enforced -- if C0 ignores it, that non-compliance is the finding.
        """
        return prompt("shared_output_contract", final_answer_words=self.final_words)

    # -- calls -------------------------------------------------------------

    def call(self, step: str, prompt_text: str, *, system: str | None = None,
             model: str | None = None, max_tokens: int = 8000) -> CallResult:
        """One role call. Appends to the trace whether it succeeded or not."""
        tag = f"{self.condition}|{step}|{self.case_id}|s{self.sample_idx}"
        res = self.client.call(prompt_text, system=system, model=model, tag=tag,
                               sample_idx=self.sample_idx, max_tokens=max_tokens)
        self.n_calls += 1
        self.cost_usd += float(res.cost_usd or 0.0)
        self.trace.append({
            "step": step,
            "model": res.model,
            "system": system,
            "prompt": prompt_text,
            "response": res.text,
            "cost_usd": float(res.cost_usd or 0.0),
            "latency_ms": int(res.latency_ms or 0),
            "cached": bool(res.cached),
        })
        if not res.ok:
            raise StepFailed(step, res.error or "empty response")
        return res

    def note_degraded(self, step: str) -> None:
        if step not in self.degraded:
            self.degraded.append(step)

    # -- record ------------------------------------------------------------

    def finish(self, final_output: str, meta: dict[str, Any],
               error: str | None = None) -> dict[str, Any]:
        """Assemble the SCHEMAS.md §3 record fragment. final_output is verbatim."""
        meta = dict(meta)
        meta["degraded_steps"] = list(self.degraded) if self.degraded else None
        for k in META_KEYS + EXTRA_META_KEYS:
            meta.setdefault(k, None)
        return {
            "final_output": final_output if error is None else "",
            "n_calls": self.n_calls,
            "cost_usd": round(self.cost_usd, 6),
            "latency_ms": int((time.time() - self._t0) * 1000),
            "error": error,
            "meta": meta,
            "trace": self.trace,
        }


# ----------------------------------------------------------------- parsing


def _norm(s: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())


def coerce_candidates(blob: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Pull a candidate list out of a model JSON object, tolerantly.

    Models wrap lists under different keys and drop fields. A parse miss must degrade
    to an empty list so the caller can decide, not crash a 1,200-call run.
    """
    if not isinstance(blob, dict):
        return []
    seq: Any = None
    for key in ("candidates", "frameworks", "models", "options", "scored"):
        v = blob.get(key)
        if isinstance(v, list) and v:
            seq = v
            break
    if seq is None:
        return []
    out: list[dict[str, Any]] = []
    for i, item in enumerate(seq):
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("framework") or item.get("title") or f"candidate_{i+1}"
        axes = item.get("axes") or item.get("dimensions") or []
        if isinstance(axes, str):
            axes = [a.strip() for a in re.split(r"[,;|]", axes) if a.strip()]
        out.append({
            "name": str(name).strip(),
            "axes": [str(a).strip() for a in axes if str(a).strip()],
            "granularity": item.get("granularity"),
            "excludes": item.get("excludes") or item.get("exclusions") or [],
            "binding_constraint": item.get("binding_constraint"),
            "hides": item.get("hides"),
            "_raw": item,
        })
    return out


def coerce_scores(blob: dict[str, Any] | None) -> list[tuple[str, float]]:
    """(name, fit_score) pairs from a scoring response. Empty list on parse failure."""
    items = coerce_candidates(blob)
    out: list[tuple[str, float]] = []
    for it in items:
        raw = it.get("_raw") or {}
        val = None
        for key in ("fit_score", "score", "fit", "rating"):
            if isinstance(raw.get(key), (int, float)):
                val = float(raw[key])
                break
        if val is None:
            continue
        out.append((it["name"], max(0.0, min(10.0, val))))
    return out


def attach_scores(candidates: list[dict[str, Any]],
                  scores: list[tuple[str, float]]) -> str:
    """Write fit_score onto candidates. Returns the match mode actually used.

    Preferred: match by name, since a real model echoes the names it was given.
    Fallback: positional, when the scorer renamed things. The mode is recorded in
    meta so a name-mismatch is visible rather than silently papered over.

    An unmatched candidate is left with fit_score None and dropped from the ranking.
    It is NOT given a zero: a candidate the scorer never scored is missing evidence,
    not evidence of a bad framework, and scoring it zero would hand the commit to
    whichever candidate happened to be parsed.
    """
    for c in candidates:
        c.setdefault("fit_score", None)
    if not scores:
        return "none"
    by_name = {_norm(n): v for n, v in scores}
    matched = sum(1 for c in candidates if _norm(c["name"]) in by_name)
    if candidates and matched == len(candidates):
        for c in candidates:
            c["fit_score"] = by_name[_norm(c["name"])]
        return "by_name"
    for i, c in enumerate(candidates):
        c["fit_score"] = scores[i][1] if i < len(scores) else None
    return "positional" if len(scores) >= len(candidates) else "positional_partial"


def distinctness(candidates: list[dict[str, Any]]) -> tuple[bool, str]:
    """Are the candidates genuinely different, or renamed twins?

    Near-duplicate := identical normalized name, or axis-set Jaccard >= 0.8.
    """
    notes: list[str] = []
    n = len(candidates)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = candidates[i], candidates[j]
            if _norm(a["name"]) and _norm(a["name"]) == _norm(b["name"]):
                notes.append(f"'{a['name']}' and '{b['name']}' share a name")
                continue
            sa = {_norm(x) for x in a["axes"] if _norm(x)}
            sb = {_norm(x) for x in b["axes"] if _norm(x)}
            if not sa or not sb:
                continue
            jac = len(sa & sb) / len(sa | sb)
            if jac >= 0.8:
                notes.append(
                    f"'{a['name']}' and '{b['name']}' overlap on {jac:.0%} of axes")
    if notes:
        return False, "; ".join(notes)
    return True, "all candidates differ on name and axes"


def format_candidates(candidates: Iterable[dict[str, Any]], *,
                      with_scores: bool = False) -> str:
    lines: list[str] = []
    for i, c in enumerate(candidates, 1):
        head = f"### Candidate {i}: {c['name']}"
        if with_scores and c.get("fit_score") is not None:
            head += f"  (fit score {c['fit_score']:.1f}/10)"
        lines.append(head)
        lines.append(f"- Axes: {', '.join(c['axes']) if c['axes'] else 'NOT STATED'}")
        if c.get("granularity"):
            lines.append(f"- Granularity: {c['granularity']}")
        exc = c.get("excludes") or []
        if isinstance(exc, str):
            exc = [exc]
        if exc:
            lines.append(f"- Deliberately excludes: {'; '.join(str(e) for e in exc)}")
        if c.get("binding_constraint"):
            lines.append(f"- Binding constraint it surfaces: {c['binding_constraint']}")
        if c.get("hides"):
            lines.append(f"- What it hides: {c['hides']}")
        lines.append("")
    return "\n".join(lines).strip()


def format_framework(fw: dict[str, Any]) -> str:
    """One chosen framework, rendered for the fill/derive step."""
    return format_candidates([fw])


CRITIQUE_OUTCOMES = ("defended", "repaired", "switched")
_OUTCOME_RE = re.compile(r"outcome\s*[:\-]\s*\**\s*(defended|repaired|switched)",
                         re.IGNORECASE)


def parse_critique_outcome(text: str) -> str | None:
    """Read the synthesizer's declared outcome out of its own final answer.

    Nothing is rewritten: this only *reads* a marker the synthesizer was asked to
    emit. If it is absent, meta records null rather than a guess.
    """
    m = _OUTCOME_RE.search(text or "")
    return m.group(1).lower() if m else None


_UNCERTAINTY = ("expected", "unexpected")


def parse_uncertainty(blob: dict[str, Any] | None) -> str | None:
    if not isinstance(blob, dict):
        return None
    for key in ("uncertainty_class", "class", "classification", "dominant_class"):
        v = blob.get(key)
        if isinstance(v, str):
            s = v.strip().lower()
            # check the longer label first: "expected" is a substring of "unexpected"
            if "unexpected" in s:
                return "unexpected"
            if "expected" in s:
                return "expected"
    return None
