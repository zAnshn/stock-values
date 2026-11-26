# DESIGN.md — PFC Spike: resolutions before implementation

Written by the orchestrator per SPIKE_BRIEF §8. Every point below is either an
under-specification in the brief or a forced deviation from it. Resolutions are
final; none of them changes cost by >2x or conflicts with §6, so per §8 I proceed
without waiting.

## 0. Hard environment constraints discovered

| Brief says | Reality on this machine | Resolution |
|---|---|---|
| `uv`, Python 3.12 | `uv` absent; Python **3.14.0rc3**; pip 25.2 | stdlib `venv` + pip; `pyproject.toml` written so `uv sync` works later |
| `anthropic` SDK + API key | **No `ANTHROPIC_API_KEY`.** Owner directed: use the Claude subscription | `claude -p` CLI subprocess as model transport (§1) |
| temperature 0.2 / 0 | CLI exposes **no temperature control** | **Deviation — §2.** Substituted with repeated sampling + variance as a primary statistic |
| fixed seeds | CLI exposes **no seed** | `sample_idx` replaces `seed`. Runs are *replayable* (content-hash cache), not *deterministic*. Stated plainly in REPORT.md |

## 1. Model transport

`harness/model_client.py` is provider-pluggable: `cli` (default), `mock`
(deterministic, zero-cost, for pipeline verification), `api` (auto-selected if
`ANTHROPIC_API_KEY` ever appears — code path present, untested).

**Context hygiene (validity-critical).** Every call runs in an empty temp cwd with
`--tools ""`, `--strict-mcp-config`, `--setting-sources ""`. Without this the
owner's `CLAUDE.md`, skills, hooks and MCP servers leak into the experiment and
contaminate every condition equally but invisibly. Prompts go over **stdin**, not
argv — Windows argv caps near 32k chars and Tier-H prompts carrying critique traces
exceed that.

**Cost.** `claude -p --output-format json` reports `total_cost_usd` even on a
subscription. We meter on that and label it *subscription-equivalent USD*
throughout. It is the correct number for §6's ">5x cost" test (a ratio, so the
subscription/API distinction cancels) and the wrong number for an invoice.

## 2. Deviation: no temperature control

§7 asks for temp 0.2 (conditions) / 0 (judges). Unavailable. Consequences:

- Between-condition deltas are measured against **higher within-condition variance**
  than the brief assumed. This makes the test *conservative*: it is harder, not
  easier, for a scaffold to show a delta. A confirm under these conditions is
  stronger than the brief required. A kill is correspondingly weaker, and must be
  reported as "not distinguishable at n=2 under uncontrolled sampling temperature"
  rather than as a clean negative.
- Mitigation: n=2 independent samples per (case, condition), and §6's variance gate
  is promoted from a footnote to a **primary reported statistic**. If within-condition
  SD swamps between-condition deltas, that is the headline finding.
- Judges at uncontrolled temperature: mitigated by two judges, position-swapped
  pairwise, and by treating the ground-truth scorer (fixed rubric against stored
  truth) as the primary metric — which §5 already mandates.

## 3. Conditions and judges — fixed strings

- **Conditions:** `claude-opus-5` for C0–C4 (owner decision). Same model for every
  condition and every internal role call. Recorded per call.
- **Judges:** no second provider available, so §5's stated fallback applies — two
  different Claude models *and* deliberately divergent personas and rubric weights:
  - **Judge A** = `claude-opus-5`, "decision scientist": weights *framework fit* and
    *falsifiability* highest.
  - **Judge B** = `claude-sonnet-5`, "operating partner": weights *actionability* and
    *assumption surfacing* highest.
  Divergence is deliberate: inter-judge agreement becomes a measured quantity rather
  than an assumption. Low agreement is itself reportable (judge validity threat).
- **Normalizer** = `claude-sonnet-5` (cheap, structure-only rewrite).

## 4. Ground-truth isolation (the brief contradicts itself)

§4's case schema nests `ground_truth` **inside** the case; §8 requires Subagent B
never to see it. Resolved by splitting: `cases/<ID>.json` carries ex-ante material
only, `cases/ground_truth/<ID>.json` carries outcome / key insight / mutation log.
`scripts/check_isolation.py` fails the run if any ground-truth key appears in a case
file, or if any file under `conditions/` or `harness/` references the ground_truth
path. Enforcement is mechanical, not by instruction — instructions to subagents are
not evidence of isolation.

## 5. Judging volume (the brief's protocol does not fit the cap)

§5 literally specifies all pairs, both orders, two judges:
18 × C(5,2)=10 × 2 × 2 = **720 pairwise calls**, on top of 360 rubric calls. At Opus
prices that alone exceeds the USD 25 cap several times over.

**Resolution — prune the pair set to what §6 actually tests.** §6 needs (a) "C2 or
higher beats C0", and (b) adjacent ablation deltas C1→C2→C3→C4. That is 7 pairs:
`C0×C1, C0×C2, C0×C3, C0×C4, C1×C2, C2×C3, C3×C4`.
Dropped: `C1×C3, C1×C4, C2×C4`. The comparison graph remains **connected**, so
Bradley–Terry still recovers a full ranking over all five conditions; the dropped
pairs are interpolated with wider intervals rather than lost.

**Pairwise runs on `sample_idx=0` only.** Variance is measured through rubric scores
across all samples, where it is far cheaper per unit of information.

Resulting volume: rubric 18×5×2×2 = 360; pairwise 18×7×2 orders×2 judges = 504;
ground-truth 18×5×2 = 180; normalization 180. Final projection is printed before
spend and re-derived from measured Tier-S smoke numbers — §7's "print projected
cost" is implemented as a *measured* projection, not a guess. If the measured
projection exceeds the cap, the runner degrades in a fixed, logged order:
pairwise→single judge, then rubric→sample 0 only, then Tier M dropped. Never silent.

## 6. Normalization is a threat to validity, not just a chore

§5 requires rewriting outputs into a fixed template before judging, because
scaffolded outputs are structurally recognizable. The real risk: **the normalizer can
launder quality differences.** If it rewrites a vague C0 answer into the same crisp
skeleton as a C4 answer, it destroys the signal being measured.

Mitigations, all reported:
1. The normalizer prompt is *structure-only, content-preserving*: it may move and
   re-label existing content, may not add, infer, sharpen, or summarize, and must
   emit `[NOT PROVIDED]` for a missing section rather than invent one.
2. Contract compliance is computed on the **raw** output before normalization, so
   C0's non-compliance cannot be silently repaired (§3 requires this).
3. A leakage audit re-scores a random subset raw-vs-normalized. Systematic divergence
   means the blinding is damaging the measurement, and the report says so.

## 7. Output-contract compliance

Parsed mechanically (no LLM) from the raw output: a recommendation is present; at
least one prediction carries a numeric confidence (`\d{1,3}\s*%` or `0.\d+`); an
explicit change-my-mind trigger exists. C0 is **never repaired**; its compliance rate
is a reported finding per §3.

## 8. Concurrency, caching, resumability

CLI calls take 10–60s; ~1,200 calls serially is untenable. Thread pool (default 5,
configurable) with bounded retries and exponential backoff. Content-hash cache keyed
on `(provider, model, system, prompt, sample_idx, prompt_version)`: an interrupted run
resumes for free, and editing one prompt invalidates only that prompt's cells. Every
request and response is appended to `results/raw/calls.jsonl`. The cost cap is checked
*before* each call; on breach the runner halts and the report is generated from
partial data and clearly labelled partial.

## 9. Scope decisions

- 18 synthetic cases now (6 per tier). `O01..O06` owner slots stubbed in
  `cases/OWNER_TODO.md`; addable later without rerunning anything, since the cache is
  keyed per case.
- C2 candidate rounds capped at 2, then forced commit, with `forced_commit` logged (§3).
- C3/C4 roles run as **separate CLI invocations**, which makes "separate contexts, no
  shared conversation" a structural property rather than a prompt instruction.
- Max 3 roles per condition (§9 respected). No fine-tuning, no UI, no persistence
  beyond run artifacts.

## 10. Amendments after live measurement (added once the CLI was authenticated)

These four were discovered by measuring, not by planning, and each changes the method.

**10.1 An explicit system prompt is mandatory on every call.** Measured with an
identical trivial prompt on `claude-sonnet-5`:

| invocation | context tokens | cost |
|---|---|---|
| bare | 37,292 | $0.03908 |
| `--tools ""` | 8,534 | $0.02141 |
| `+ --setting-sources ""` | 8,382 | $0.00311 |
| `+ --strict-mcp-config` | 8,382 | $0.00311 |
| `+ explicit --system-prompt` | **184** | **$0.00114** |

Omitting `--system-prompt` makes the CLI load its full agentic system prompt, so every
condition would answer *as a coding agent with tools* rather than as an analyst — a
contamination that would apply to all conditions but silently, and cost ~35x more.
`ModelClient` now always sends one and warns if a caller omits it. **C0's system prompt
is deliberately minimal and neutral**; giving the baseline an analyst persona would
strengthen the bar we are trying to beat and corrupt the ablation.

**10.2 Verbosity is a confound.** An unconstrained baseline answer measured 5,986
output tokens. Judges reward length, so an unconstrained condition can win on bulk
rather than decision quality. All conditions now share one final-answer budget
(`output_limits.final_answer_words`, 900), applied identically so the comparison stays
fair, with `max_tokens` set well above it so nothing truncates mid-sentence — a
truncated answer is a data artifact that reads to a judge as a bad answer. This also
cut projected token volume ~4x.

**10.3 Reported cost is not comparable across models.** Measured on identical calls:

| model | CLI-reported | token-derived at API prices | ratio |
|---|---|---|---|
| `claude-opus-5` | $0.0919 | $0.4560 | **5.0x** |
| `claude-sonnet-5` | $0.0821 | $0.0813 | 1.0x |

The subscription under-reports Opus by ~5x. §6's "≤5x cost" criterion compares
conditions that all run on the *same* model, so the ratio is unaffected — but any
absolute dollar figure must be labelled with which basis it uses. The report gives
both, and `analyze.py` flags disagreement beyond 2x.

**10.4 Budget cap raised 25 → 150 (owner-approved).** The measured full-run projection
is ~$116 metered (~$460 API-equivalent) across ~1,836 calls, ~6–9h wall clock. The
brief's $25 default would have aborted about a quarter of the way through the
conditions, before any judging. Run order is staged **S → H → M**: every §6 criterion
depends on Tier H, so it runs second rather than last, and Tier M is the declared
drop-candidate if rate limits bite. Any such drop is reported, never silent.

**10.5 The ablation is a NESTED (paired) design, and execution must be staged.**
C2, C3 and C4 emit byte-identical candidate-generation prompts for a given
`(case_id, sample_idx)`, so C3 inherits C2's candidate set and framework choice, and C4
inherits C3's critique. Only C0 and C1 are independent draws.

Kept deliberately. It is the *better* experiment, not merely the cheaper one: the
C2→C3→C4 deltas isolate exactly one mechanism each with candidate-generation noise
removed. Under §2's uncontrolled sampling temperature, noise is the primary threat to
this spike, and pairing is the strongest available defence against it.

Two consequences, both handled rather than tolerated:

1. **Execution must be staged by condition** — `C0,C1,C2`, then `C3`, then `C4`. In one
   pooled scheduler the rungs race: C3 sometimes wins and draws its own candidates,
   sometimes loses and inherits C2's. That would make *some* cells paired and others
   not, which is worse than either choice consistently applied. Staging makes the
   pairing deterministic. This is a correctness requirement, not an optimisation.
2. **Analysis must not mix paired and unpaired comparisons.** Only **C2→C3 and C3→C4**
   are paired — those are the rungs that actually share a candidate set. **C1→C2 is
   unpaired**: C1 constructs its own framework and shares nothing with C2, so the
   pairing justification does not reach it. Everything involving C0 is likewise
   unpaired. Paired deltas bootstrap within-pair differences; unpaired ones use
   independent-sample bootstrap. Each delta in `analysis.json` records `paired` and
   `paired_basis` so the distinction is auditable rather than assumed.
   Bradley–Terry's independence assumption is violated on the C2/C3/C4 sub-graph, so
   swap-averaged win-rates are reported alongside it and the caveat is flagged in
   `analysis.json`.

   Measured effect of pairing where it legitimately applies: the C2→C3 rubric CI
   tightened from `[0.133, 1.167]` unpaired to `[0.383, 0.933]` paired.

A residual risk the report must state: because C3/C4 inherit C2's framing, they may be
more similar to each other than to C0/C1, which would *compress* the measured C2→C3→C4
deltas. That bias is conservative — it makes added mechanisms look weaker, never
stronger — so a positive delta survives it and a null delta is partly attributable to
it. This is why a null C3/C4 result will be reported as "no room to act" versus "no
effect" only where `candidates_distinct` and the critique markers can tell them apart.

**10.6 Length is a live confound, deliberately measured rather than suppressed.**
Measured on the real Tier-S smoke, with an *identical* "under 900 words" instruction
given to every condition:

| condition | mean words | mean cost | mean latency |
|---|---|---|---|
| C0 | 826 | $0.052 | 48s |
| C1 | 1,137 | $0.080 | 70s |
| C2 | 976 | $0.036/call | 29s/call |
| C3 | 1,109 | $0.139/call | 112s/call |
| C4 | 1,322 | $0.050/call | 31s/call |

C4 emits ~60% more text than C0. Two candidate responses, and the choice matters:

- *Tighten the cap until all conditions comply.* Rejected. C1's specification requires
  it to **show the filled framework**; squeezing that into C0's word budget would
  handicap the mechanism under test in the opposite direction, and we would be
  measuring compression skill rather than decision quality.
- *Keep the instruction identical and measure the difference.* Chosen. Differential
  compliance is itself data: verbosity is part of the over-structuring cost H3 asks
  about, and the brief's §6 explicitly wants over-structuring surfaced.

Because judge-derived metrics are vulnerable to length, `analyze.py` reports a
`length_bias` block: within-condition (not merely pooled) correlation between word
count and rubric score, the same split per judge, and `pairwise_longer_wins_rate` —
the swap-averaged rate at which the longer of two presented outputs won. Near 0.50
means length is inert and the results stand as measured; materially above it means the
pairwise numbers are partly a length artifact and the report must discount them.
`length_confound_flag` fires automatically so this cannot be overlooked.

**10.7 C4's revision loop may never fire.** On both Tier-S smoke cases C4 classified
the dominant uncertainty as `unexpected` before framework choice but `expected` after
it, and `framework_revised` was False. If that holds across the full run, the C3→C4
delta is zero *by construction* — the mechanism had no occasion to act. The report must
distinguish "uncertainty modulation does not help" from "uncertainty modulation never
engaged", using `framework_revised` and the pre/post classification counts. Tier H,
which is built to contain frame errors, is where it should fire if it fires anywhere.

## 11. Known limitations carried into the report

- No temperature/seed control (§2) — the dominant methodological caveat.
- n=2 samples is thin for variance estimation; bootstrap CIs will be wide and are
  reported as such rather than smoothed over.
- 18 cases × 3 tiers = 6 cases per tier; a 15-point pairwise win-rate difference on
  Tier H (§6's confirm bar) is measured on 6 cases × 2 judges × 2 orders. This is
  underpowered for a confident confirm and adequate for a confident kill. Reported.
- Judges are Claude models judging Claude outputs — a shared-blindspot risk no
  amount of persona divergence removes. This is why §5's ground-truth scorer is
  treated as primary.
