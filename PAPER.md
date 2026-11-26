# Stock values instead of estimates

**Mid-size language models read case text reliably but return the same graded judgement on almost every case. GPT-5 and Fable 5 do not show the same pattern. A small-sample report on decision scaffolds, with a cheap test that would have saved most of the work.**

Eray Fedai · experiments August 2026, report November 2026

*Status: technical report, not peer reviewed. Sample sizes are small and most scoring was done by a language model. Section 8 lists what that leaves open.*

---

## Summary

I set out to test whether an agent that explicitly searches over problem framings makes better decisions than a plain prompt. On 18 business decision cases it did not. On the two Claude models tested it scored lower than the plain prompt, with the caveats that the plain prompt was already at the top of the scale and that the loss sits almost entirely in cases whose reference answer I constructed myself.

Looking for the cause, I rebuilt eight classical decision procedures as executable modules, where the model extracts and grades and code does the arithmetic. Four findings came out of that, in descending order of how well they are supported:

1. **A variance check is cheap and catches empty procedures.** Before measuring quality, check whether each elicited quantity varies across cases at all. On Llama 3.3 70B, five of six judgement-heavy procedures failed this check for a few dollars.
2. **On the open-weight models tested, graded judgements collapsed to a stock value.** On Llama 3.3 70B, 157 of 180 elicited failure probabilities in the pre-mortem procedure were exactly 0.8, while extraction of stated facts worked in the same runs. Most procedures were measured on that one model only.
3. **The collapse did not replicate on frontier models.** A follow-up run with GPT-5, Gemini 3.1 Pro, DeepSeek V4 Pro and Fable 5 showed spread-out probabilities and varied reversibility grades. The collapse is therefore a property of the models I first tested, not of language models in general. Whether the frontier models' varied estimates are accurate was not measured.
4. **One model followed a random number that looked computed.** On Llama 3.3 70B, injecting a randomised but authoritative-sounding "computed verdict" lowered the decision score from 0.944 to 0.500 (of 2). This rests on one model and 18 cases.

---

## 1. The scaffold ablation

Five conditions, each adding one mechanism to the one before:

| | mechanism added |
|---|---|
| **C0** | none, plain prompt |
| **C1** | construct and show an explicit decision model |
| **C2** | + generate at least three candidate frameworks, score them, commit past a margin |
| **C3** | + adversarial critique in a separate context, then defend, repair or switch |
| **C4** | + classify uncertainty as expected or unexpected, forcing frame revision |

**Cases.** 18 ex-ante business decision cases in three difficulty tiers. Eight are paraphrased from public postmortems or product histories, so their reference answer is what actually happened. Ten are original constructions, and their reference answer is a "defensible correct answer" written together with the case.

**Scoring.** Each answer was scored 0 to 2 against the reference by `claude-opus-5` acting as judge. No human scored any answer (see section 8).

**Results, mean score of 2:**

| model | samples per case | C0 | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|---|
| Claude Opus 5 | 2 | 1.972 | 1.972 | 1.806 | 1.611 | 1.444 |
| Claude Haiku 4.5 | 2 | 1.639 | 1.611 | 1.417 | 0.861 | 0.917 |
| Gemma 4 31B | 1 | 1.833 | 1.500 | 1.111 | 1.167 | 1.167 |
| Llama 3.3 70B | 1 | 0.944 | 0.667 | 0.611 | 0.833 | 0.667 |
| Hermes 3 70B | 1 | 0.722 | 0.889 | 0.778 | 0.722 | 0.778 |
| GPT-4o mini | 1 | 0.722 | 0.722 | 0.722 | 0.667 | 0.667 |
| Phi-4 | 1 | 0.611 | 0.722 | 0.611 | 0.667 | 0.722 |
| Llama 3.1 8B | 1 | 0.500 | 0.278 | 0.333 | 0.389 | 0.389 |

Differences to C0 with 95% bootstrap intervals, resampling the 18 cases:

| | C2 − C0 | C3 − C0 | C4 − C0 |
|---|---|---|---|
| Opus 5 | −0.167 [−0.31, −0.03] | −0.361 [−0.53, −0.19] | −0.528 [−0.81, −0.28] |
| Haiku 4.5 | −0.222 [−0.56, +0.11] | −0.778 [−1.00, −0.53] | −0.722 [−1.03, −0.39] |

**What this supports.** On Opus 5 and Haiku 4.5, critique (C3) and uncertainty modulation (C4) lowered the score. No condition on any model showed a gain that stands out from noise; Hermes 3 and Phi-4 show small positive point estimates on single samples.

**What it does not support.**

- *The plain prompt was at the ceiling.* Opus 5 at C0 scored 2 of 2 on 35 of 36 runs. An improvement could not have been measured on this set.
- *The loss sits in the constructed cases.* Split by reference type, Opus 5 at C4 scores 1.875 on the eight documented cases (C0: 2.000) and 1.100 on the ten constructed ones (C0: 1.950). The scaffolds mostly moved the model away from the answer the case author had in mind. That may be a real loss or an artefact of how the reference answers were written.
- *The trend across models is confounded.* Across the eight models, baseline score and scaffold harm correlate at r = −0.84 (C3) and r = −0.91 (C4). But a model that starts at 0.5 of 2 has little room to fall and one that starts at 1.97 has little room to rise, so some negative correlation is built in. I do not read this as "stronger models are harmed more".

Two diagnostics from the Opus 5 runs are more informative than the scores:

- The critic never chose "defend" in 36 runs (29 repairs, 7 switches), including on the easy tier where the baseline was almost always right.
- The prospective uncertainty classifier returned `unexpected` on 36 of 36 runs.

A component that always returns the same answer carries no information. That observation led to the rest of the work.

---

## 2. Naming a framework does nothing measurable

Twenty arms on Llama 3.3 70B, each differing from the baseline by one inserted sentence that names a professional framework (Monte Carlo, Pareto, SWOT, BCG matrix and others). One sample per case, 18 cases.

Arm means ranged from 0.667 to 1.056 against a baseline of 0.944. The best was +0.111 (Pareto), the worst −0.278 (BCG matrix). With 18 cases and twenty comparisons, none of this is distinguishable from noise, including the one nominally significant negative.

---

## 3. Eight procedures as executable modules

Each procedure was split so that the model answers bounded questions under schema-constrained decoding and code does all arithmetic. Every run emits an artefact that code can check, for example a payoff matrix or a list of cited text spans.

Before any quality measurement, each procedure had to pass "manufacturing gates" on the 18 cases with two samples each:

- **E1** artefacts parse in at least 98% of runs.
- **E2** no categorical output has a modal share above 80%.
- **E4** when the fact the procedure should react to is injected into the case, the artefact changes in at least 70% of cases where it can.

**Where each procedure was measured.** Real options and reference-class forecasting ran on six models (Llama 3.1 8B, Qwen 3.8 27B, Gemma 4 31B, Mistral Medium 3.5, Llama 3.3 70B, DeepSeek V4 Pro). A seventh, Qwen 3.8 2.4T, returned too few parseable artefacts to be measured. The other six procedures ran on Llama 3.3 70B only.

| Procedure | Result | Model(s) |
|---|---|---|
| Pre-mortem | 157 of 180 elicited probabilities exactly 0.8 | Llama 3.3 70B |
| Real options | reversibility `PARTLY_REVERSIBLE` on 36 of 36 runs at 8B; split 18/18 at 70B | six models |
| Prospect-theory detector | verdict `HOLD` on 29 of 36 (81%, threshold 80%) | Llama 3.3 70B |
| Decision quality, six elements | overall score 0.0 on 36 of 36 | Llama 3.3 70B |
| Robust decision making | at most two of three effect levels used in 36 of 36 runs | Llama 3.3 70B |
| Value-focused thinking | "genuinely new alternatives" at the maximum of 4 on 36 of 36 | Llama 3.3 70B |
| Reference-class forecasting | one of three anchor judgements near-constant (86–94% modal) | six models |
| Take-the-Best | passed the gates; prediction at chance (section 4) | Llama 3.3 70B |

**Three caveats on this table.**

- *Some failures were mine.* The decision-quality score takes a minimum over binary checks and is almost always zero. The pre-mortem combines five causes with a noisy-OR that cannot fall below 0.5. An early real-options run used a cost rate that made "never commit" the only output. Code does arithmetic auditably, which is how these were found, but saturating aggregators are a failure class of their own.
- *Reference-class forecasting was not a fair test.* 20 to 27 of 36 runs drew on placeholder rows in the reference database, and the one near-constant anchor (`precedent_success` = false) may simply be correct for these cases.
- *A constant answer is not always a wrong answer.* The gate flags outputs that do not vary. It cannot tell a model that fails to estimate from a case set in which the true value barely varies.

The cleanest single result is the pre-mortem: five failure causes per case, each with a probability, and 87% of all probabilities identical. In the same runs the model's cited text spans were verified in the case text in 178 of 180 instances. It found the relevant sentences and then graded them all the same.

---

## 4. Extraction against a dictated truth

To measure extraction directly, 90 further cases were generated in which seven features were assigned in advance, for example whether a deadline is stated. Llama 3.3 70B then answered yes or no for each feature. One case failed to parse, leaving 623 checkable points.

| Feature | accuracy |
|---|---|
| precedent stated | 89/89 |
| external shock named | 89/89 |
| downside quantified | 89/89 |
| deadline stated | 88/89 |
| recovery stated | 88/89 |
| single counterparty | 83/89 |
| two estimates conflict | 63/89 (71%) |

Overall 94.5%, precision 90.6%, recall 99.7%. The one feature that requires comparing two statements, not spotting one, is the one that drops.

Limits: one model; the cases were themselves written by a language model following the assignment, so an "error" can also mean the generator did not write what it was told to. Using these extracted features to predict where the model disagrees with itself (Take-the-Best) gave 53.3% against a 50.5% baseline, which is chance.

---

## 5. The frontier check

After the work above I ran the three clearest collapse measurements again on four newer models, as a deliberate attempt to falsify the general claim. 18 cases, one sample.

| | Pre-mortem: most common probability (share of 90) | distinct values | Real options: reversibility grades |
|---|---|---|---|
| Llama 3.3 70B (original, two samples) | 0.8 (87% of 180) | not counted | 18 irreversible, 18 partly |
| Llama 3.1 8B (original, two samples) | not run | not run | 36 partly |
| DeepSeek V4 Pro | 0.65 (46%) | 7 | 13 irreversible, 5 partly |
| Gemini 3.1 Pro | 0.85 (23%) | 12 | 14 irreversible, 4 partly |
| GPT-5 | 0.65 (20%) | 16 | 3 irreversible, 11 partly, 4 easily |
| Fable 5 | 0.35 (23%) | 11 | 6 of 18 runs produced an artefact |

**The stock-value pattern is gone on GPT-5, Gemini 3.1 Pro and Fable 5, and weaker on DeepSeek V4 Pro.** All three effect levels were used in most robust-decision-making runs on GPT-5, Gemini 3.1 Pro and Fable 5.

The procedures still failed the gates on these models, but for other reasons: the pre-mortem's noisy-OR aggregator fired on 18 of 18 cases for three of the four models (my aggregator, see section 3), and the faithfulness probe had only zero to four movable cases per cell, which is too few to read.

So the claim in the first version of this report, that language models do not estimate, does not hold. What holds is narrower: the open-weight models I tested in August 2026, chiefly Llama 3.3 70B, returned stock values where an estimate was asked for, and current frontier models return varied ones. Whether those varied estimates track anything real is a separate question that this work did not measure.

---

## 6. Deference to a number that looks computed

Real options was the one procedure that reached a quality comparison. Five arms on Llama 3.3 70B, 18 cases, two samples, same judge and references as section 1:

| arm | score (0–2) |
|---|---|
| A0 plain prompt | 0.944 |
| A1 method named only | 0.944 |
| C structure control, length-matched | 0.861 |
| A2 computed verdict injected as given | 0.806 |
| A2r same sentence, verdict and numbers drawn at random | 0.500 |

- A2 − A2r = +0.306 [0.06, 0.56]. The real computation carried some signal.
- A2 − A0 = −0.139 [−0.39, +0.11]. It did not beat the plain prompt.
- A2r − A0 = −0.444 [−0.78, −0.11]. A random verdict, worded as if computed, lowered the score.

On this model, a number presented as externally computed was followed without being checked. If that holds more widely, any system that injects computed facts into a prompt amplifies its own elicitation errors. It has not been tested on a second model.

---

## 7. What I take from it

- **Run the variance check first.** For any scaffold built on elicited estimates, look at whether the estimate varies across cases before measuring anything else. It costs a few dollars and an afternoon.
- **Test on the model you will deploy.** The collapse was real on one generation of models and absent on the next. A result of this kind has a short shelf life.
- **Audit the aggregator as well as the model.** Three of my eight procedures were broken by my own arithmetic.
- **Treat injected numbers as a risk.** The deference result is thin, but the failure would be silent, so it is worth replicating before relying on tool outputs in a decision prompt.

---

## 8. Limitations

- **Small samples.** 18 cases carry every quality result. Only medium to large effects were detectable.
- **Model-scored, not human-scored.** One model (Opus 5) judged all answers, including Opus 5's own. A blinded human ranking of six cases was prepared and has not been done. Two model judges on a separate rubric agreed only weakly (r = 0.34) and preferred longer, more elaborate answers, so the reference-based score is the only one used here.
- **Ten of 18 reference answers are constructed.** For those, "correct" means "matches the answer written with the case". The scaffold losses on Opus 5 are concentrated there.
- **Ceiling.** The plain prompt on Opus 5 was nearly perfect, so the benchmark could show harm but not benefit.
- **Uneven coverage.** Six of eight procedures were measured on a single model. The deference result and the extraction result are single-model.
- **No temperature or seed control** on the Claude runs, which went through the command-line client.
- **Possible contamination.** The eight documented cases paraphrase public events that models may recognise.
- **Frontier check is one sample per case** and its gate failures are confounded with my aggregator choices.

## 9. Open items

1. Complete the blinded human ranking in `pfc-spike/human_eval/` and report agreement with the model judge.
2. Repeat the five-arm deference comparison on at least two further models, including one frontier model.
3. Re-run the pre-mortem variance check on the frontier models with a non-saturating aggregator.

---

## 10. Reproduction and cost

Code, cases, gate protocol and result files are in `pfc-spike/`. The harness is resumable and caches by content hash.

| | calls | cost |
|---|---|---|
| OpenRouter, main programme | 11,375 | $13.98 |
| Claude models via command-line client (Opus 5, Sonnet 5, Haiku 4.5) | 3,751 | covered by a subscription; $152.86 at list prices |
| Frontier check (four models) | 2,308 | about $13.70 metered; the Fable 5 figure of $0.02 looks like a metering error |

The main programme logged 15,126 billed calls in total and 10,720 cache hits.

Two operational notes that cost time:

- Omitting an explicit system prompt on the Claude command-line client loads its full agentic prompt, about 37,000 context tokens instead of under 200.
- Reasoning models spend `max_tokens` on reasoning before emitting content. At a tight budget the body comes back empty with no error. Three models were scored as procedure failures before this was caught.

---

*Note. An earlier internal draft claimed that language models in general do not estimate. That claim was withdrawn after the frontier check in section 5. Every number in this report can be recomputed with `python pfc-spike/scripts/verify_paper_numbers.py`.*
