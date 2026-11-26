# PFC Spike — Results and Verdict

**Verdict: KILL the scaffold as built. The thesis itself is NOT refuted — the benchmark
could not test it upward.**

Run `pfc-spike-001` · 18 cases × 5 conditions × 2 samples = 180 cells, 0 errors ·
`claude-opus-5` throughout · 1,967 billed calls · **$101.91 metered** (~$318
API-equivalent) · written by the orchestrator from raw results.

---

## 1. The one-paragraph answer

Explicit prospective framework search did not beat a plain prompt. It **lost,
monotonically, on every tier, on the primary metric, at up to 8x the cost.** Each rung
above C1 removed quality: C0 1.972 → C4 1.444 on ground truth (0–2 scale), a cumulative
−3.8 SD. But the result carries a hard asterisk that changes what you should conclude:
**C0 scored a perfect 2/2 on 100% of Tier M and 100% of Tier H runs.** There was no
headroom left for any scaffold to win. This spike could only ever have detected harm,
and it detected harm. It could not have detected benefit even if benefit existed.

---

## 2. Primary metric — ground truth (§5 designates this the highest-value metric)

Mean score 0–2 against stored outcomes. n=12 per tier-cell, n=36 pooled.

| tier | C0 | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|
| S | 1.917 | 1.917 | 1.833 | 1.500 | 1.333 |
| M | 2.000 | 2.000 | 1.750 | 1.500 | 1.167 |
| H | 2.000 | 2.000 | 1.833 | 1.833 | 1.833 |
| **ALL** | **1.972** | **1.972** | **1.806** | **1.611** | **1.444** |
| 95% CI | [1.92, 2.00] | [1.92, 2.00] | [1.67, 1.92] | [1.44, 1.78] | [1.19, 1.67] |

### Ablation deltas (§6 requires naming which mechanism carried the delta)

| step | mechanism added | Δ ground truth | vs noise (SD=0.139) |
|---|---|---|---|
| C0→C1 | explicit framework construction | **+0.000** | 0.0× |
| C1→C2 | evidence accumulation over ≥3 candidates | −0.167 | −1.2× |
| C2→C3 | adversarial critique | **−0.194** | −1.4× |
| C3→C4 | uncertainty modulation | −0.167 | −1.2× |
| **C0→C4** | **cumulative** | **−0.528** | **−3.8×** |

**No mechanism carried a positive delta.** No *single* adjacent step clears the noise
floor individually — `variance_swamps_deltas` = **True**, exactly the condition §6 flags
as kill-relevant on its own. The cumulative gradient does clear it decisively, and C0's
and C4's confidence intervals do not overlap.

The honest reading of each rung:

- **C1 is free.** Making the model construct and show an explicit decision model costs
  1.37x and changes quality by exactly nothing. It is neither help nor harm.
- **Everything above C1 destroys value**, and does so smoothly rather than at one bad rung.

---

## 3. Verdict against the §6 criteria, stated literally

| §6 criterion | Required | Measured | Met? |
|---|---|---|---|
| **Confirm** | C2+ beats C0 on Tier H by ≥15pp pairwise | C0 beats C2 **0.96**, C3 **0.88**, C4 **0.88** on Tier H | **No — inverted** |
| | AND ≥0.5 mean ground-truth advantage | C0 2.000 vs C2/C3/C4 1.833 → **−0.167** | **No — inverted** |
| | AND ≤5x cost | C3 **8.27x**, C4 **6.98x** | **No** |
| **Weak confirm** | beats C0 on Tier H at >5x cost | does not beat C0 on any tier | **No** |
| **Kill** | no scaffolded condition beats C0 on Tier H beyond noise | none does; all lose | **Yes** |
| | OR loses on S/M badly enough that a router cannot save it | loses on S **and** M **and** H | **Yes, doubly** |

A tier-router ("only scaffold hard cases") is the usual rescue for this result pattern.
**It does not apply here.** Routing works when scaffolds win somewhere and lose
elsewhere. These scaffolds lose everywhere, and lose *most* on Tier M (C4 1.167 vs C0
2.000), which is precisely the tier a router would send them.

### Supporting evidence, all pointing the same way

**Pairwise win rate for C0** (swap-averaged, both judges, n=72/pair):

| | vs C1 | vs C2 | vs C3 | vs C4 |
|---|---|---|---|---|
| all tiers | 0.71 | **0.97** | 0.85 | 0.85 |
| Tier H | 0.62 | 0.96 | 0.88 | 0.88 |

Bradley–Terry strengths: **C0 3.924**, C1 1.227, C3 0.803, C4 0.674, C2 0.384.

Note the judges rank **C3 above C2**, while ground truth ranks C2 above C3. Where the two
metrics disagree, §5 designates ground truth primary — and §6 sees the disagreement
elsewhere too: judges preferred the longer answer in scaffold-vs-scaffold pairs. Read the
pairwise tables as "which answer looks better", not "which answer was right".

**Frame-error rate rose with scaffolding** — the opposite of the thesis. Share of runs
adopting the stored `wrong_framing`: C0 0.0%, C1 0.0%, C2 2.8%, C3 5.6%, C4 5.6%.
The machinery built to prevent frame error *introduced* it.

**Output-contract compliance fell with scaffolding**, computed on raw output and never
repaired: C0 86%, C1 100%, C2 86%, C3 72%, **C4 61%**. More apparatus, worse adherence
to the required output format. Note C0's 86% is a finding in its own right (§3): an
unscaffolded prompt complied with a 3-part contract 31 times out of 36 unaided.

**Quality per dollar** (ground-truth score per metered USD): C0 **34.9**, C1 25.5,
C2 13.1, C3 3.5, C4 3.7. C3 buys a tenth of C0's efficiency.

---

## 4. Why it failed — mechanism diagnostics

This is the actionable part. The scaffolds did not fail because they were poorly
implemented; every mechanism *ran*. They failed because of what the mechanisms did.

**The critic never once defended a framework.** Across all 36 C3 runs, `critique_outcome`
was `repaired` (29) or `switched` (7). **Zero defences.** Including 12/12 on Tier S,
where the correct answer is meant to be obvious. A critic with a standing mandate to
attack will always find something to attack. On cases where the initial read was already
right — which, given C0's 97% perfect score, is nearly all of them — manufactured
objections can only move the answer away from correct. This is the single largest
negative delta in the ladder (−0.194) and it has a clean causal story.

**C4's prospective classification is degenerate.** `uncertainty_class_pre` was
`unexpected` on **36 of 36 runs**. It never once said "expected". A classifier with one
output carries zero information. Only the *post*-choice classification varied (14
expected / 22 unexpected), and revision fired 24/36. So whatever C4 did, it was
retrospective revision — **not the prospective meta-reasoning the thesis is about.** The
C3→C4 delta does not test the hypothesis you wanted tested.

**C2's evidence threshold failed to separate candidates 28% of the time** (30/108 runs
hit `forced_commit`). The drift-diffusion analog reached its cap and committed anyway.
Candidate *diversity* worked fine — `candidates_distinct` never failed once — so the
problem is not that the model generated three copies of one framework. It is that three
genuinely different frameworks scored close enough that the margin rule could not choose,
which is what you would expect when the case does not actually turn on framing.

**The pattern across all four:** these mechanisms add deliberation where the binding
constraint was never framing. Opus 5 reads these cases correctly on the first pass; the
scaffolds then talk it out of a right answer.

---

## 5. The asterisk that matters most: the benchmark saturated

**C0 scored 2/2 on 97% of all runs — 100% of Tier M and 100% of Tier H.**

| tier | C0 runs scoring a perfect 2/2 |
|---|---|
| S | 11/12 (92%) |
| M | **12/12 (100%)** |
| H | **12/12 (100%)** |

And the **Tier-H trap rate was 0.0% for every condition, including C0.** The cases built
so that "a matrix/2x2 framing produces confident nonsense" did not trip the baseline even
once. Tier H was hard for humans and for the models of a year ago; it is not hard for
Opus 5.

Three consequences you should not skip:

1. **§6's confirm criterion was unreachable by construction.** "≥0.5 mean ground-truth
   advantage over C0 on Tier H" cannot happen when C0 is already at the maximum. The
   measurement instrument had no upward range.
2. **The kill is sound in the direction it measured.** A ceiling blocks detecting
   *improvement*; it does not block detecting *degradation*, and degradation is what we
   saw, at 3.8 SD with non-overlapping CIs. "These scaffolds make Opus 5 worse" is
   well-supported.
3. **"Prospective meta-reasoning is worthless" is NOT supported.** What is supported is
   narrower and still useful: *on decision cases a frontier model already answers
   correctly, adding framework search subtracts value.* Whether it helps where the model
   genuinely fails is untested, because this test set contains no such cases.

---

## 6. Validity: what could overturn this, honestly

| Threat | Status |
|---|---|
| **Benchmark ceiling** | **Real and severe.** The dominant limitation. See §5. |
| Length confound | **Present but does not explain the result.** `length_confound_flag` = **True**: shorter answers won **0.665** [0.62, 0.71] overall. But excluding C0 pairs it drops to **0.426** [0.36, 0.50] — among scaffold-vs-scaffold matchups the *longer* answer wins slightly. A generic brevity bias would appear everywhere; instead it reverses. So the effect is not a judge preference for brevity, and C0's dominance is not a length artifact. **The two numbers must be read together; either alone misleads.** |
| **Judges disagree with ground truth** | **Newly surfaced, and it matters.** Bradley–Terry ranks C3 (0.803) *above* C2 (0.384); ground truth ranks them the other way (C2 1.806 > C3 1.611). The judges prefer the more elaborate answer exactly where the stored outcome says it is worse. This is the same direction as the longer-wins-among-scaffolds effect above and is likely the same phenomenon: **model judges reward visible deliberation.** It is a reason to weight §2 over §3, not a reason to doubt the kill — both metrics still put C0 on top. |
| Judge validity | **Weak.** Inter-judge Pearson r = **0.336**, 26% of position-swapped pairs flipped verdict, position bias 0.391. The model judges are noisy and, per the row above, biased toward elaboration. They should not carry the verdict alone — which is why ground truth is primary and why `human_eval/` exists. |
| Normalizer laundering | **Minor but non-zero.** 18 normalizer fallbacks, concentrated in C3 (8) and C4 (6). `recommendation_materialized` rises monotonically C0 0.08 → C4 0.36. Most likely the raw-text regex under-detects recommendations buried in scaffolded prose. Either way this would flatter the scaffolds, so it does not threaten a kill. |
| Leakage audit | **Thin.** n=20 total. Overall raw−normalized +0.030 [−0.08, 0.17]; C4 alone +0.240 on n=5. Underpowered. |
| No temperature/seed control | Inflates within-condition variance, making the test conservative. It makes a confirm harder, a kill weaker. Stated in DESIGN §2. |
| Nested design | C2/C3/C4 share candidate sets, so they may be more similar to each other than to C0/C1. This *compresses* the C2→C3→C4 deltas — conservative for those steps. |
| Duplicate records | Found and fixed before analysis. Two judging processes briefly shared the output directory; 1,085 duplicate rows dropped. Point estimates barely moved; CIs had been **31–41% too narrow**. Ground truth was never affected. Now locked via `output_lock()`. |

---

## 7. What I would build next / what I would kill

**Kill outright:**
- **C3 adversarial critique.** Worst delta (−0.194), 8.27x cost, and a mechanism that
  cannot say "this is fine". Do not rebuild it with a better prompt; the failure is
  structural. A critic role only pays where the base rate of error is high.
- **C4 uncertainty modulation as specified.** Its prospective half never fired. It is
  retrospective revision wearing the label of the thesis.
- **The "commit past a margin" threshold (C2)** in its current form — 28% forced commits
  means the rule mostly did not decide anything.

**Keep — this is the one asset the spike produced:**
- **C1 costs 1.37x and is quality-neutral.** An explicit, shown decision model changes no
  outcomes but makes reasoning auditable. If you want the decision log for calibration
  tracking (the actual moat in the original thesis), C1 is where you get it for almost
  free. Ship the artifact, not the search.
- **The harness itself.** Resumable, content-hash cached, isolation-enforced, cost-capped,
  with two mutually blind builder agents. That is the eval infrastructure your moat needs
  and it now exists and works.

**Fix before any rerun — the benchmark, not the agent:**
This is the single highest-value next step. The test set cannot measure what you care
about because Opus 5 solves it. Build Tier H⁺ from cases where **a frontier model
demonstrably fails cold** — screen candidate cases with C0 first and keep only those
where C0 scores 0 or 1. Then the question becomes answerable in both directions. Until
that exists, no scaffold result on this benchmark can confirm anything.

**Before you trust any of the above:** fill in `human_eval/` (6 blinded cases, ~10
minutes, key hidden) **before** re-reading this report. With inter-judge r = 0.336, your
hand ranking is the only independent check on whether the judges measured anything real.
If your ranking contradicts the judges, believe yourself and discount §3's pairwise
tables — the ground-truth results in §2 stand either way.

---

## 8. What this cost

$101.91 metered (~$318 API-equivalent) against a $150 cap, ~5h wall clock, 1,967 billed
calls, zero failed cells. Conditions $41.04, judging $60.87.

Reported vs token-derived cost reconciles at 0.32 overall on `claude-opus-5` — the
subscription under-reports Opus by roughly 3x. Every cost *ratio* in this report compares
conditions on the same model, so the ratios are unaffected; the absolute dollars are
subscription-metered, not invoice figures.
