# conditions/ — the ablation ladder

Each rung adds **exactly one** mechanism to the rung below it. Everything below the new
rung is held byte-identical, which is what makes a between-condition delta attributable
to the mechanism rather than to incidental prompt drift.

| Cond | Mechanism added | Roles | Model calls | `meta` emitted (beyond the always-null schema keys) |
|---|---|---|---|---|
| **C0** | none — baseline | 1 (neutral) | **1** | none; all-null by construction |
| **C1** | explicit framework construction: classify decision + information regime, select/construct a model with named axes, stated granularity and explicit exclusions, fill it completely, derive the verdict from it | 1 (neutral) | **1** | none |
| **C2** | evidence accumulation (drift-diffusion analog): ≥3 genuinely different candidate frameworks, scored 0–10 on explicit fit criteria in a separate call, commit only on a margin | 1 (neutral) | **3** (5 if a second round is needed) | `forced_commit`, `n_candidate_frameworks`, `chosen_framework_name`, `margin_over_runner_up`, `n_rounds`, `candidates_distinct`, `candidate_names`, `score_match_mode` |
| **C3** | adversarial critique: a critic with a different objective attacks the committed framework, a synthesizer defends / repairs / switches and writes the final answer | 3 (neutral, critic, synthesizer) | **5** (7 with a second round) | C2's, plus `critique_outcome` |
| **C4** | uncertainty modulation (ACh/NE analog): classify the dominant uncertainty before *and* after framework choice; `unexpected` forces a framework revision loop instead of within-frame optimisation | 3 (neutral, critic, synthesizer) | **7** (8 with revision, up to 10 with a second round) | C3's, plus `uncertainty_class`, `uncertainty_class_pre`, `uncertainty_class_post`, `framework_revised` |

`meta` always carries all eight SCHEMAS.md §3 keys; a key that does not apply to a rung
is `null`, never faked. `degraded_steps` is non-null only when a JSON parse fell back or
a marker was missing, so a degraded cell is visible instead of silently averaged in.

## Files

```
c0.py .. c4.py     one pipeline each, no prompt text
_common.py         plumbing only: prompt loading, trace bookkeeping, record assembly
_mechanisms.py     the two steps more than one rung uses (evidence accumulation, fill+derive)
prompts/*.md       every word sent to a model
```

`_mechanisms.py` is shared deliberately. C3 is *defined* as "C2 plus critique"; if each
rung owned a private copy of the accumulation loop the copies would drift and the
ablation would quietly stop being an ablation.

## Prompt composition

Final-answer prompts are assembled as `body + shared_output_contract.md`, so all five
conditions inherit an identical contract and an identical word target. Internal draft
steps get `suffix_draft.md` instead — the contract belongs to whichever call produces
the judged answer.

| File | Used by |
|---|---|
| `c0_system.md` … `c4_system.md` | the constructor-role system prompt for that condition — **byte-identical on purpose**; `_common._check_system_drift` warns loudly if one diverges, because a stronger persona on C1–C4 than on C0 would make the ladder measure persona instead of scaffold |
| `shared_output_contract.md` | every condition's final answer (C0 included) |
| `c0_baseline.md` | C0 |
| `c1_construct.md` | C1 |
| `c2_candidates.md`, `c2_candidates_round2_addendum.md`, `c2_score.md` | C2, C3, C4 |
| `fill_derive.md`, `commit_note_{clear,forced,revised}.md`, `suffix_draft.md` | C2, C3, C4 |
| `role_critic.md`, `c3_critic.md`, `role_synthesizer.md`, `c3_synthesize.md` | C3, C4 |
| `c4_classify_pre.md`, `c4_classify_post.md`, `c4_revise.md`, `c4_synthesize_addendum.md` | C4 |

## Properties that are structural, not requested

- **No repair, ever.** `final_output` is verbatim model text for every condition. C0's
  contract compliance is a measured finding, not something the harness fixes.
- **Separate contexts for C3/C4 roles.** Each role is its own `client.call()`; the
  transport keeps no conversation state, so there is nothing to leak. The critic
  receives the case, the filled framework artifact, and its own instructions — never
  the candidate list, the fit scores, or the commit margin.
- **Only `case_text` reaches a model.** No other case field is ever serialised into a
  prompt; `id` is used for call tags and nothing else.
- **Every call carries an explicit system prompt and an explicit `max_tokens`.**
  Omitting the system prompt makes the CLI load its full agentic prompt (~35x context
  cost, and the model answers as a coding agent).
- **Identical output limits across conditions.** Judges reward length, so an
  unconstrained condition could win on bulk. Token ceilings sit well above the word
  target so nothing truncates mid-sentence.

## Cache reuse across rungs — read before projecting cost

C2, C3 and C4 issue byte-identical `candidates_r1` / `score_r1` prompts for the same
`(case, sample_idx)`, so on a shared cache the later rungs get those steps as cache
hits. Running the full ladder over one `(case, sample)`:

| | issued | billed on a cold cache |
|---|---|---|
| C0 + C1 + C2 + C3 + C4 | 17 | **11** (13–14 when C4 revises its frame) |

This is a validity property as much as a cost one, and it cuts both ways — see the
handoff notes. It also means **billed call counts depend on the order conditions run
in**, which is why `--conditions` order and cache state should be recorded for any run
whose cost is being reported.
