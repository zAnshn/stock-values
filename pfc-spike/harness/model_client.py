"""Model transport for the PFC spike. Orchestrator-owned, shared by conditions and judges.

One class, three providers:
  cli   - `claude -p` subprocess against the owner's Claude subscription (default)
  mock  - deterministic, zero-cost; verifies the pipeline without spending
  api   - anthropic SDK; auto-preferred when ANTHROPIC_API_KEY exists

Responsibilities that live HERE and nowhere else (SCHEMAS.md §9):
content-hash caching, retries, cost capping, and full request/response logging.
Conditions and judges must never implement their own transport.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from harness.io import append_jsonl, load_env, resolve

load_env()  # CLAUDE_CODE_OAUTH_TOKEN must reach spawned `claude -p` subprocesses

# Errors worth retrying: transient server/ratelimit. 401 is NOT retryable.
RETRYABLE_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 529}


class BudgetExceeded(RuntimeError):
    """Raised before a call that would breach the configured hard cap."""


class AuthError(RuntimeError):
    """Raised on 401 - the CLI token needs `claude setup-token`. Never retried."""


@dataclass
class CallResult:
    text: str
    cost_usd: float = 0.0
    latency_ms: int = 0
    cached: bool = False
    model: str = ""
    error: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.text.strip())


class ModelClient:
    def __init__(self, config: dict[str, Any], provider: str | None = None,
                 quiet: bool = False):
        self.cfg = config
        pcfg = config.get("provider", {})
        self.kind = provider or pcfg.get("kind", "cli")
        if self.kind == "cli" and os.environ.get("ANTHROPIC_API_KEY"):
            # An API key gives real temperature/seed control; prefer it if present.
            self.kind = "api"
        self.binary = pcfg.get("cli_binary", "claude")
        self.timeout_s = int(pcfg.get("per_call_timeout_s", 420))
        self.max_retries = int(pcfg.get("max_retries", 3))
        self.backoff_s = float(pcfg.get("retry_backoff_s", 5))
        self.extra_flags = [str(f) for f in pcfg.get("extra_flags", [])]
        # MEASURED: omitting --system-prompt makes the CLI load its full agentic
        # system prompt (37,292 ctx tokens vs 184, ~35x the cost) AND frames every
        # answer as a coding agent. Both are fatal to the experiment, so a system
        # prompt is ALWAYS sent; this is only the fallback if a caller forgets.
        self.default_system = (pcfg.get("default_system")
                               or "You are a helpful assistant.")
        self.warn_on_default_system = bool(pcfg.get("warn_on_default_system", True))
        self.prompt_version = config.get("run", {}).get("prompt_version", "v1")
        self.default_model = config.get("models", {}).get("condition", "claude-opus-5")
        self.quiet = quiet

        bcfg = config.get("budget", {})
        self.cap = float(bcfg.get("hard_cap_usd", 25.0))
        self.warn_at = float(bcfg.get("warn_at_fraction", 0.6)) * self.cap
        self.abort_on_cap = bool(bcfg.get("abort_on_cap", True))

        paths = config.get("paths", {})
        self.cache_dir = resolve(paths.get("cache", "results/cache"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.calls_log = resolve(paths.get("raw", "results/raw"), "calls.jsonl")
        self.calls_log.parent.mkdir(parents=True, exist_ok=True)

        self._spent = 0.0
        self._n_calls = 0
        self._n_cached = 0
        self._lock = threading.Lock()
        self._warned = False
        self._isolated_cwd: Path | None = None
        self._api_client = None

        self._recover_spend()

    # ---------------------------------------------------------------- budget

    def _recover_spend(self) -> None:
        """Resuming must not reset the meter. Re-sum uncached spend from the log."""
        if not self.calls_log.exists():
            return
        total = 0.0
        n = 0
        with open(self.calls_log, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not rec.get("cached"):
                    total += float(rec.get("cost_usd") or 0.0)
                    n += 1
        self._spent, self._n_calls = total, n
        if total and not self.quiet:
            print(f"[client] resumed prior spend: ${total:.4f} over {n} billed calls")

    @property
    def spent(self) -> float:
        with self._lock:
            return self._spent

    @property
    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {"spent_usd": round(self._spent, 4), "billed_calls": self._n_calls,
                    "cache_hits": self._n_cached, "cap_usd": self.cap,
                    "provider": self.kind}

    def _check_budget(self) -> None:
        with self._lock:
            spent, n = self._spent, self._n_calls
        if spent >= self.cap and self.abort_on_cap:
            raise BudgetExceeded(
                f"hard cap reached: ${spent:.4f} >= ${self.cap:.2f}. "
                f"Raise budget.hard_cap_usd or narrow run.tiers/run.conditions.")
        if spent >= self.warn_at and not self._warned:
            self._warned = True
            avg = spent / max(n, 1)
            if not self.quiet:
                print(f"[client] WARNING {spent/self.cap:.0%} of cap used "
                      f"(${spent:.2f}/${self.cap:.2f}); mean ${avg:.4f}/call")

    # ----------------------------------------------------------------- cache

    def _cache_key(self, prompt: str, system: str | None, model: str,
                   sample_idx: int, schema: dict[str, Any] | None = None) -> str:
        payload = json.dumps({
            "provider": self.kind, "model": model, "system": system or "",
            "prompt": prompt, "sample_idx": sample_idx,
            "prompt_version": self.prompt_version,
            "schema": schema,   # constrained and free decoding must not share a cache cell
        }, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _cache_get(self, key: str) -> CallResult | None:
        f = self.cache_dir / f"{key}.json"
        if not f.exists():
            return None
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        if d.get("error"):  # never serve a cached failure
            return None
        return CallResult(text=d.get("text", ""), cost_usd=0.0,
                          latency_ms=int(d.get("latency_ms", 0)), cached=True,
                          model=d.get("model", ""), raw=d.get("raw", {}))

    def _cache_put(self, key: str, res: CallResult) -> None:
        if res.error or not res.text.strip():
            return
        f = self.cache_dir / f"{key}.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "text": res.text, "cost_usd": res.cost_usd, "latency_ms": res.latency_ms,
            "model": res.model, "raw": res.raw,
        }, ensure_ascii=False), encoding="utf-8")
        tmp.replace(f)

    # ------------------------------------------------------------ public API

    def call(self, prompt: str, *, system: str | None = None, model: str | None = None,
             tag: str = "", sample_idx: int = 0, max_tokens: int = 8000,
             schema: dict[str, Any] | None = None,
             reasoning: dict[str, Any] | None = None) -> CallResult:
        """Call a model.

        NOTE on `max_tokens`: honoured by the `api` provider only. The `claude -p`
        CLI has no max-output-tokens flag. `CLAUDE_CODE_MAX_OUTPUT_TOKENS` does take
        effect but returns `is_error=True` with `stop_reason=stop_sequence` — a hard
        truncation flagged as failure, which is exactly the data artifact we refuse to
        introduce (a truncated answer reads to a judge as a bad answer). Under `cli`,
        length is therefore controlled prompt-side via `output_limits.final_answer_words`.
        `max_tokens` is accepted and logged but has no effect. This is documented rather
        than silently ignored.
        """
        model = model or self.default_model
        if system is None:
            if self.warn_on_default_system and not self.quiet:
                print(f"[client] WARNING tag={tag or '-'} sent no system prompt; "
                      f"falling back to neutral default. Conditions and judges "
                      f"should pass an explicit one.")
            system = self.default_system
        key = self._cache_key(prompt, system, model, sample_idx,
                              {"s": schema, "r": reasoning})

        cached = self._cache_get(key)
        if cached is not None:
            with self._lock:
                self._n_cached += 1
            self._log(tag, model, system, prompt, cached, sample_idx, key)
            return cached

        self._check_budget()

        last: CallResult | None = None
        for attempt in range(1, self.max_retries + 1):
            t0 = time.time()
            try:
                if self.kind == "mock":
                    res = self._call_mock(prompt, system, model, sample_idx)
                elif self.kind == "api":
                    res = self._call_api(prompt, system, model, max_tokens)
                elif self.kind == "openrouter":
                    res = self._call_openrouter(prompt, system, model, max_tokens,
                                                schema, reasoning)
                else:
                    res = self._call_cli(prompt, system, model)
            except AuthError:
                raise
            except Exception as exc:  # transport-level blowup
                res = CallResult(text="", error=f"{type(exc).__name__}: {exc}",
                                 model=model)
            res.latency_ms = res.latency_ms or int((time.time() - t0) * 1000)

            with self._lock:
                self._spent += res.cost_usd
                if res.cost_usd or res.error is None:
                    self._n_calls += 1

            if res.ok:
                self._cache_put(key, res)
                self._log(tag, model, system, prompt, res, sample_idx, key)
                return res

            last = res
            retryable = res.raw.get("retryable", True)
            if attempt < self.max_retries and retryable:
                sleep = self.backoff_s * (2 ** (attempt - 1))
                if not self.quiet:
                    print(f"[client] retry {attempt}/{self.max_retries} "
                          f"tag={tag or '-'} in {sleep:.0f}s: {res.error}")
                time.sleep(sleep)
                continue
            break

        final = last or CallResult(text="", error="unknown failure", model=model)
        self._log(tag, model, system, prompt, final, sample_idx, key)
        return final

    def _log(self, tag: str, model: str, system: str | None, prompt: str,
             res: CallResult, sample_idx: int, key: str) -> None:
        append_jsonl(self.calls_log, {
            "ts": time.time(), "tag": tag, "provider": self.kind, "model": model,
            "sample_idx": sample_idx, "cache_key": key, "cached": res.cached,
            "cost_usd": res.cost_usd, "latency_ms": res.latency_ms,
            "error": res.error, "system": system, "prompt": prompt,
            "response": res.text, "usage": res.raw.get("usage"),
        })

    # ------------------------------------------------------------- providers

    def _cwd(self) -> Path:
        """Empty scratch cwd so no CLAUDE.md / skills / hooks leak in. DESIGN §1."""
        if self._isolated_cwd is None:
            d = Path(tempfile.mkdtemp(prefix="pfc_isolated_"))
            self._isolated_cwd = d
        return self._isolated_cwd

    def _call_cli(self, prompt: str, system: str | None, model: str) -> CallResult:
        binary = shutil.which(self.binary) or self.binary
        cmd = [binary, "-p", "--model", model, "--output-format", "json",
               "--max-turns", "1"]
        cmd += self.extra_flags
        # Always sent - see default_system note in __init__.
        cmd += ["--system-prompt", system or self.default_system]

        try:
            proc = subprocess.run(
                cmd, input=prompt, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=self.timeout_s,
                cwd=str(self._cwd()),
            )
        except subprocess.TimeoutExpired:
            return CallResult(text="", model=model,
                              error=f"timeout after {self.timeout_s}s",
                              raw={"retryable": True})

        blob = _last_json_object(proc.stdout)
        if blob is None:
            tail = (proc.stderr or proc.stdout or "")[-400:]
            return CallResult(text="", model=model,
                              error=f"unparseable CLI output (rc={proc.returncode}): {tail}",
                              raw={"retryable": proc.returncode != 0})

        cost = float(blob.get("total_cost_usd") or 0.0)
        if blob.get("is_error"):
            status = blob.get("api_error_status")
            msg = str(blob.get("result") or "CLI reported error")
            if status == 401 or "OAuth" in msg or "authenticate" in msg.lower():
                raise AuthError(
                    "Claude CLI is not authenticated for subprocess use "
                    "(401). Run `claude setup-token` in a terminal, then re-run.")
            return CallResult(text="", cost_usd=cost, model=model, error=msg,
                              raw={"retryable": status in RETRYABLE_STATUS or status is None,
                                   "status": status})

        return CallResult(text=str(blob.get("result") or ""), cost_usd=cost,
                          latency_ms=int(blob.get("duration_ms") or 0), model=model,
                          raw={"usage": blob.get("usage"),
                               "session_id": blob.get("session_id")})

    def _call_api(self, prompt: str, system: str | None, model: str,
                  max_tokens: int) -> CallResult:
        if self._api_client is None:
            import anthropic  # imported lazily: optional dependency
            self._api_client = anthropic.Anthropic()
        temp = float(self.cfg.get("temperature", {}).get("condition", 0.2))
        kwargs: dict[str, Any] = {"model": model, "max_tokens": max_tokens,
                                  "temperature": temp,
                                  "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        msg = self._api_client.messages.create(**kwargs)
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        usage = {"input_tokens": msg.usage.input_tokens,
                 "output_tokens": msg.usage.output_tokens}
        return CallResult(text=text, cost_usd=_api_cost(model, usage), model=model,
                          raw={"usage": usage})

    def _call_openrouter(self, prompt: str, system: str | None, model: str,
                         max_tokens: int,
                         schema: dict[str, Any] | None = None,
                         reasoning: dict[str, Any] | None = None) -> CallResult:
        """OpenRouter (OpenAI-compatible). stdlib only - no new dependency.

        Unlike the `cli` transport this DOES honour temperature and max_tokens, so
        runs on this provider are closer to SPIKE_BRIEF §7 than the Claude-CLI runs
        were. That difference is a confound when comparing across providers and is
        recorded per call in `raw.temperature`.
        """
        import urllib.error
        import urllib.request

        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            return CallResult(text="", model=model,
                              error="OPENROUTER_API_KEY not set",
                              raw={"retryable": False})
        temp = float(self.cfg.get("temperature", {}).get("condition", 0.2))
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {
            "model": model, "messages": msgs, "max_tokens": max_tokens,
            "temperature": temp,
            "usage": {"include": True},   # ask OpenRouter to return real cost
        }
        if reasoning is not None:
            # Reasoning tokens are billed against max_tokens and are emitted
            # BEFORE any content. On a closed-set micro-call there is nothing to
            # reason about, and leaving it on made qwen3.8-27b and -2.4t return
            # empty bodies on 310 and 206 calls respectively even at 700 tokens.
            payload["reasoning"] = reasoning
        if schema:
            # Grammar-constrained decoding. Deletes the unconstrained-emission failure
            # class outright (we measured 45/90 parse failures on a 14B model without
            # it). JSONSchemaBench shows constrained decoding also slightly IMPROVES
            # accuracy at 8B, so this is not a quality trade. Keep schemas flat -
            # engine coverage, not model size, is the binding constraint.
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            }
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}",
                     "Content-Type": "application/json",
                     "HTTP-Referer": "https://local/pfc-spike",
                     "X-Title": "pfc-spike"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as fh:
                d = json.loads(fh.read())
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            # Some reasoning models refuse to have reasoning switched off at all
            # (measured: qwen3.8-2.4t returns 400). For those the only remedy is a
            # budget large enough to cover the reasoning tokens AND the answer, so
            # retry once without the flag and with a much larger allowance.
            if (exc.code == 400 and reasoning is not None
                    and "reasoning" in detail.lower()):
                return self._call_openrouter(prompt, system, model,
                                             max(max_tokens * 10, 8000), schema, None)
            return CallResult(text="", model=model,
                              error=f"HTTP {exc.code}: {detail}",
                              raw={"retryable": exc.code in RETRYABLE_STATUS,
                                   "status": exc.code})
        except Exception as exc:
            return CallResult(text="", model=model,
                              error=f"{type(exc).__name__}: {exc}",
                              raw={"retryable": True})

        if d.get("error"):
            msg = str(d["error"])
            return CallResult(text="", model=model, error=msg,
                              raw={"retryable": True})
        choices = d.get("choices") or []
        if not choices:
            return CallResult(text="", model=model,
                              error=f"no choices in response: {str(d)[:200]}",
                              raw={"retryable": True})
        text = (choices[0].get("message") or {}).get("content") or ""
        usage = d.get("usage") or {}
        finish = choices[0].get("finish_reason")
        if not text.strip() and finish == "length":
            # Reasoning models spend the max_tokens budget on reasoning tokens before
            # emitting any content, so a tight budget yields an EMPTY body with no error.
            # Left implicit this is silent and lethal: two whole ladder rungs scored as
            # procedure failures when in truth they never produced a token of output.
            return CallResult(
                text="", cost_usd=float(usage.get("cost") or 0.0), model=model,
                error=(f"empty content, finish_reason=length: max_tokens={max_tokens} "
                       f"was consumed before any content was emitted (reasoning model?)"),
                raw={"retryable": False, "finish_reason": finish, "usage": usage})
        cost = float(usage.get("cost") or 0.0)
        return CallResult(text=text, cost_usd=cost, model=model,
                          raw={"usage": {"input_tokens": usage.get("prompt_tokens"),
                                         "output_tokens": usage.get("completion_tokens")},
                               "temperature": temp,
                               "finish_reason": choices[0].get("finish_reason"),
                               "provider": d.get("provider")})

    def _call_mock(self, prompt: str, system: str | None, model: str,
                   sample_idx: int) -> CallResult:
        """Deterministic stand-in. Emits a superset JSON object when the caller asks
        for JSON, otherwise a contract-compliant markdown answer."""
        h = hashlib.sha256(f"{prompt}|{system}|{sample_idx}".encode()).hexdigest()
        n = int(h[:4], 16)
        wants_json = "json" in (prompt[-1500:] or "").lower()
        if wants_json:
            body = json.dumps({
                "candidates": [
                    {"name": f"Framework-{h[0:3]}", "axes": ["axis_a", "axis_b"],
                     "fit_score": 7 + (n % 3), "hides": "tail risk",
                     "binding_constraint": "cash runway"},
                    {"name": f"Framework-{h[3:6]}", "axes": ["axis_c", "axis_d"],
                     "fit_score": 5 + (n % 2), "hides": "second-order effects",
                     "binding_constraint": "channel access"},
                    {"name": f"Framework-{h[6:9]}", "axes": ["axis_e"],
                     "fit_score": 4, "hides": "optionality",
                     "binding_constraint": "regulatory timing"},
                ],
                "winner": f"Framework-{h[0:3]}", "margin": 1.0 + (n % 3),
                "decision_type": "resource_allocation_under_uncertainty",
                "information_regime": "incomplete_stable",
                "uncertainty_class": "expected" if n % 2 else "unexpected",
                "verdict": "defended" if n % 3 else "repaired",
                "framework_revised": bool(n % 4 == 0),
                "scores": {"framework_fit": 4 + (n % 4), "assumption_surfacing": 3 + (n % 5),
                           "falsifiability": 2 + (n % 6), "actionability": 4 + (n % 4),
                           "calibration_readiness": 3 + (n % 5)},
                "identified_key_insight": n % 3, "would_have_avoided_failure": n % 3,
                "fell_for_wrong_framing": bool(n % 5 == 0),
                "score": n % 3,
                "winner_label": "A" if n % 2 else "B",
                "confidence": ["clear", "slight", "tie"][n % 3],
                "justification": f"Mock justification {h[:8]}.",
            })
            return CallResult(text=f"```json\n{body}\n```", cost_usd=0.0, model=model,
                              latency_ms=5, raw={"mock": True})
        text = (
            f"## Recommendation\n\nProceed with option {'A' if n % 2 else 'B'} "
            f"({h[:6]}), staged over two quarters.\n\n"
            f"## Reasoning\n\nThe binding constraint is cash runway, not market size. "
            f"Mock reasoning trace {h[6:14]}.\n\n"
            f"## Predictions\n\n- {60 + (n % 30)}%: the pilot clears 200 paying seats "
            f"within 90 days.\n- {50 + (n % 20)}%: churn stays under 4% monthly.\n\n"
            f"## What would change my mind\n\nIf the pilot conversion rate falls below "
            f"8% in the first 30 days, the framing was wrong and I would switch.\n"
        )
        return CallResult(text=text, cost_usd=0.0, model=model, latency_ms=5,
                          raw={"mock": True})


# ------------------------------------------------------------------ helpers

_API_PRICES = {  # USD per 1M tokens (input, output)
    "claude-opus-5": (15.0, 75.0),
    "claude-sonnet-5": (3.0, 15.0),
    "claude-haiku-4-5-20251001": (1.0, 5.0),
}


def _api_cost(model: str, usage: dict[str, Any]) -> float:
    pin, pout = _API_PRICES.get(model, (3.0, 15.0))
    return (usage.get("input_tokens", 0) * pin
            + usage.get("output_tokens", 0) * pout) / 1_000_000


def _last_json_object(stdout: str) -> dict[str, Any] | None:
    """The CLI may prepend noise; take the last line that parses as a JSON object."""
    if not stdout:
        return None
    for line in reversed([l for l in stdout.splitlines() if l.strip()]):
        s = line.strip()
        if s.startswith("{"):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
    s = stdout.strip()
    if s.startswith("{"):
        try:
            obj = json.loads(s)
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def extract_json(text: str) -> dict[str, Any] | None:
    """Pull the first JSON object out of a model response. Used by B and C.

    Tolerant by design: models fence inconsistently, and a parse failure must
    degrade to None so callers can fall back rather than crash a 1,200-call run.
    """
    if not text:
        return None
    fenced = []
    marker = "```"
    idx = 0
    while True:
        start = text.find(marker, idx)
        if start == -1:
            break
        nl = text.find("\n", start)
        if nl == -1:
            break
        end = text.find(marker, nl)
        if end == -1:
            break
        fenced.append(text[nl + 1:end])
        idx = end + len(marker)
    for block in fenced:
        b = block.strip()
        if b.startswith("{"):
            try:
                return json.loads(b)
            except json.JSONDecodeError:
                pass
    depth, start = 0, -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start >= 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    start = -1
    return None
