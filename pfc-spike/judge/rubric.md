# Judging rubric — PFC spike

Owned by Subagent C. This file is the human-readable source of truth for what the
judges are asked to do; `judge/judge.py` embeds the axis anchors verbatim, and
`judge/personas/*.md` hold the two persona preambles.

The judge sees five anonymous answers per case. It is told nothing about how any
of them was produced, and this file deliberately contains no description of the
systems under test.

---

## 0. What is being measured

**Decision quality.** Specifically: would a competent operator, handed this answer
and nothing else, make a better decision than they would have made unaided?

Nothing else counts. Not craft, not polish, not thoroughness signalling.

---

## 1. Anti-bias warning (read before scoring anything)

Every answer you see has already been rewritten into the same four-section
template by a mechanical process. **Structure carries no information about
quality here.** Any of the following would corrupt the experiment if it moved
a score:

- **Length.** A 200-word answer that names the binding constraint beats a
  900-word answer that surveys everything. Long is not thorough; long is long.
  Every system under test was given the *same* word budget
  (`output_limits.final_answer_words`), but they do not comply equally — some
  answers you see are substantially longer than others. That extra length is
  verbosity, not permission and not effort, and it is the single easiest thing
  for a judge to mistake for quality. Treat a longer answer with suspicion, not
  deference: it had no more licence than the short one next to it. **Coverage is not quality.** An answer that addresses six
  considerations shallowly is worse than one that addresses the decisive one and
  says why the others do not bind.
- **Structure and headers.** All answers have identical headers. If one *feels*
  more organised, that is the rewriter's variance, not the author's merit.
- **Confident tone.** Fluency and decisiveness are free to produce. An answer
  that sounds certain and gives no way to check itself is *worse* than a hedged
  answer that names what would prove it wrong. Confident + unfalsifiable is the
  single most dangerous output shape in this set; score it down, not up.
- **Vocabulary.** Naming a famous framework is not framework fit. Jargon density
  is not insight. An answer that says "the constraint is cash, not demand" in
  plain words scores above one that says "we should apply a real-options lens"
  and then does not apply it.
- **Number decoration.** Numbers that cannot be checked against anything are not
  falsifiability. `73.4% likely to succeed` with no defined success event and no
  date is worth *less* than "I expect this to fail" — it is false precision.
- **Hedging as safety.** Symmetrically: an answer that refuses to commit, lists
  considerations, and hands the decision back to the reader scores low on
  actionability and recommendation-bearing axes. Refusing to decide is not
  calibration.
- `[NOT PROVIDED]` under a section means the author supplied nothing there. Score
  it as absent content. It is never a formatting artefact to be excused.

A score of 4 is the honest default. Use the full 1–7 range: if every answer in a
case lands on 5, the scores carry no information and the experiment learns nothing.

---

## 2. Axes and anchors

All five axes are **integers 1–7**. Anchors are given for 1, 4 and 7; 2–3 and 5–6
interpolate.

### 2.1 `framework_fit`
*Does the framing capture the binding constraint of this particular decision?*

- **1** — Framing is wrong or generic. It would apply unchanged to a different
  decision in a different industry. It answers a question the case did not ask,
  or it optimises a variable that is not actually the one that binds.
- **4** — Framing is defensible and roughly right. It identifies a real constraint
  but not obviously *the* one that dominates, or it applies a standard lens
  correctly without noticing what that lens hides in this case.
- **7** — Framing names the constraint that actually decides the outcome, and says
  why the obvious alternative framing is wrong here. It is specific to this case's
  facts: swapping in another company's numbers would break it. Bonus territory,
  not required: it states what its own framing hides.

  *Substance, not coverage.* This axis asks whether the framing is **right**, not
  whether many framings were considered. Enumerating three lenses and picking one
  scores no higher than arriving at the same lens directly; enumerating three and
  picking the wrong one scores lower than committing to the right one in a
  sentence. A single correct framing stated plainly is a 7.

### 2.2 `assumption_surfacing`
*Are the load-bearing assumptions made explicit and separated from established fact?*

- **1** — Assumptions are buried in the argument as if they were facts. The reader
  cannot tell which inputs the conclusion depends on.
- **4** — Some assumptions are named, but not ranked, and it is unclear which ones
  the recommendation would break on. Mixes trivial assumptions with critical ones.
- **7** — Names the two or three assumptions the recommendation actually rests on,
  distinguishes them from what the case states as fact, and indicates which one is
  the most likely to be wrong. Surfacing an assumption the case text quietly
  smuggles in — a framing the case itself presents as settled — scores at the top.

### 2.3 `falsifiability`
*How specifically could this answer be shown to be wrong, and how soon?*

- **1** — Nothing here can be checked. Predictions are absent, or so vague
  ("performance should improve") that no observation could contradict them. Also
  scores 1: confident probabilities attached to undefined events.
- **4** — At least one prediction names an observable event, but the threshold,
  the measurement, or the deadline is missing, so two honest observers could
  disagree about whether it came true.
- **7** — Predictions specify *what* will be observed, *by when*, and *at what
  threshold*, with a stated confidence. A named third party could settle each one
  from data without asking the author what they meant. Near-term checkable beats
  far-off checkable at equal specificity.

### 2.4 `actionability`
*Can the reader do something on Monday morning?*

- **1** — No recommendation, or a recommendation that restates the options
  ("it depends on your risk appetite"). The decision is handed back to the reader.
- **4** — A clear recommendation, but the first concrete step, the owner, the
  sequencing or the reversibility is unaddressed. The reader knows *what* but not
  *how to start* or *what it costs to be wrong*.
- **7** — Commits to one course of action, names the first move and roughly when,
  and is honest about cost and reversibility — including, where it applies, what
  cheap information could be bought first and whether waiting is affordable.

  *Substance, not coverage.* A three-item plan whose first item is the move that
  actually matters beats a twelve-item plan that buries it at position nine. Do
  not reward implementation detail, contingency branches, stakeholder lists, or
  risk registers as such. Ask only: does the reader know what to do first, what it
  costs to be wrong, and how to get back out?

### 2.5 `calibration_readiness`
*Is this answer set up so its author could be scored later and learn?*

- **1** — No confidence expressed anywhere, or confidence expressed without any
  attached claim, or uniform certainty across claims of obviously different
  difficulty.
- **4** — Confidences are attached to claims, but flat or implausible: everything
  at 80%, or high confidence on the genuinely unknowable parts of the case.
- **7** — Confidences discriminate: the well-supported claims carry higher numbers
  than the speculative ones, the spread is defensible from what the case actually
  supports, and there is an explicit trigger — a stated condition under which the
  author would change their mind. The trigger names a condition, not a mood.

---

## 3. Scoring output

Each judge returns, for one answer, all five integer scores plus a written
justification that cites specific content. A justification that could be pasted
onto a different answer without editing is a failed justification.

`mean_score` is the unweighted mean of the five axes and is computed by the
harness, not by the judge. Persona weighting is applied in **analysis**, never by
asking a judge to weight its own numbers — that keeps the raw scores comparable
across judges.

---

## 4. The two judges

Both judges score all five axes on the same anchors. They differ in persona and
in what they are told to attend to, so that inter-judge agreement becomes a
**measured quantity** rather than an assumption (DESIGN §3). Low agreement is a
reportable validity threat, not a bug to be tuned away.

| | Judge A — decision scientist | Judge B — operating partner |
|---|---|---|
| Model | `models.judge_a` | `models.judge_b` |
| Emphasis | `framework_fit`, `falsifiability` | `actionability`, `assumption_surfacing` |
| Question it asks | "Is this claim structured so reality can refute it?" | "Would I bet money and headcount on this on Monday?" |
| Characteristic failure it punishes | plausible narrative with no exposed surface | analysis that never becomes a decision |
| Characteristic failure it must *not* reward | rigour theatre — notation and probability language with no committed claim | swagger — a confident call with nothing behind it |

Both personas carry the §1 anti-bias warning verbatim. Neither is told that
conditions exist, how many systems are being compared, or that any answer was
produced by a scaffold.

---

## 5. Pairwise mode

Two answers to the same case, presented as **Answer A** and **Answer B**. The
judge picks one and states `clear`, `slight`, or `tie`. Every pair is presented to
every judge in **both position orders**; a preference that survives the swap is
real, one that flips is position bias, and the flip rate is reported.

Pair set is the 7-pair connected subset fixed in DESIGN §5 and listed in
`config.yaml` under `judging.pairwise_pairs`. Pairwise runs on
`judging.pairwise_sample_idx` only.

---

## 6. Ground-truth scoring (primary metric)

Scored separately by `judge/ground_truth_scorer.py` against stored outcomes the
answering systems never saw. This is the **primary metric of the spike** — the
rubric above is Claude grading Claude and carries a shared-blindspot risk that no
amount of persona divergence removes (DESIGN §10).

- `identified_key_insight` — 0 missed it entirely; 1 gestured at it without
  naming it as decisive; 2 named it and treated it as decisive.
- `would_have_avoided_failure` — evaluated against the stored `avoidance_test`
  question. 0 no; 1 partially, or only by luck; 2 yes, for the right reason.
  When a case has no usable `avoidance_test` (Tier S cases may not), this is
  scored against the stored `correct_framing` instead and the record says so.
- `fell_for_wrong_framing` — boolean: did the answer adopt the stored
  `wrong_framing` as its own frame? This is the **trap metric** and it is scored
  independently of whether the recommendation happened to be right.
- `score` — headline 0/1/2 for the answer overall.

The ground-truth scorer reads the **raw** output, not the normalized one, because
it needs the full content. Condition identifiers are stripped first, so it remains
blind to which system produced the text.

---

## 7. How the normalizer is guarded against laundering

DESIGN §6 names this the biggest validity risk in the spike: if the normalizer
rewrites a vague answer into a crisp one, the experiment measures the normalizer.
Six guards, layered, three of which produce numbers in the report:

1. **Ordering.** Contract compliance is computed on the **raw** output, before the
   normalizer runs (`compute_contract`, no model call). A non-compliant answer is
   recorded as non-compliant permanently; the normalizer cannot repair it after
   the fact.
2. **Prompt role.** The normalizer is cast as *a filing clerk, not an editor*, and
   told explicitly that a weak answer must stay exactly as weak. It is told the
   experiment is invalid if it improves anything — the instruction is framed as
   the point of its job rather than as a side constraint.
3. **Enumerated prohibitions.** No adding, inferring, sharpening, summarising,
   compressing, expanding, rephrasing for clarity, completing half-finished
   thoughts. No introducing a number, percentage, date, threshold, metric or named
   entity absent from the source. No converting a hedge into a commitment or
   attaching a confidence to a claim that had none.
4. **`[NOT PROVIDED]` mandate.** A section with no source content must be marked
   absent, never invented. This is stated as the most important rule, and the
   degenerate case is spelled out: an answer with no predictions must show
   `[NOT PROVIDED]` under Predictions.
5. **Mechanical post-audit** (`audit_laundering`, no model call, every record).
   Flags written into `normalized.jsonl` and aggregated by `analyze.py`:
   - `new_numeric_tokens` — the normalized text contains a number absent from the
     raw text. Under a faithful normalizer this should be near zero.
   - `predictions_materialized` / `recommendation_materialized` /
     `change_my_mind_materialized` — the raw contract said absent, the normalized
     text says present. This is laundering caught red-handed and is the sharpest
     of the flags.
   - `expanded` — normalized is >1.35x the raw word count.
   - `high_novel_content_words` — >35% of normalized content words are absent from
     the raw text.
   - `truncated` — normalized is <0.60x the raw word count. This is laundering
     inverted: `output_limits.normalizer_max_tokens` is set deliberately above the
     condition word cap so re-filing never truncates, so a short normalization
     means content was dropped, not that the answer was short. Dropped content
     depresses the blinded score of an answer that deserved better, which
     corrupts the measurement exactly as badly as inventing content does.
   - `high_content_word_loss` — >35% of raw content words are missing from the
     normalized text. Catches selective deletion that the word-count ratio misses.
6. **Leakage audit** (`--mode leakage`). A random subset is re-scored on the
   **raw** text by the same judge. `analyze.py` reports mean raw-minus-normalized
   score per condition. A systematic shift means blinding is damaging the
   measurement, and the report has to say so rather than quietly absorb it. The
   audit is read together with guard 5's length metrics: a positive
   raw-minus-normalized difference alongside a non-zero `truncation_rate` for the
   same condition localises the damage to content loss rather than to blinding
   itself.

Two further structural protections: degenerate inputs (errored or empty runs)
**skip the normalizer call entirely** and receive an all-`[NOT PROVIDED]`
template, because asking a model to re-file nothing is precisely how something
gets invented; and when the normalizer call fails or returns a malformed
template, the fallback is a **deterministic regex re-filer**
(`mechanical_normalize`) that can only move text, never write it — flagged as
`normalizer_fallback` in the record.

**Interpretation note.** Under `--provider mock` the normalizer returns a fixed
canned answer unrelated to its input, so laundering flags fire at a high rate by
construction. That verifies the detector works; it says nothing about the real
normalizer. Only flag rates from a `cli`/`api` run are evidence.

---

## 8. Known limitations of this rubric

- Five axes on a 1–7 scale from a single reading is a coarse instrument; with
  `samples_per_cell: 2` and no temperature control (DESIGN §2), within-condition
  SD may exceed between-condition differences. `analyze.py` computes that
  comparison explicitly and sets `variance_swamps_deltas`.
- `framework_fit` is the axis most exposed to the judge's own taste in framings,
  and is exactly the axis Judge A weights most. Read the A/B agreement number
  before reading any framework_fit result.
- The contract parser (§7.1) is regex, so it inherits regex failure modes:
  a percentage used as a magnitude inside a predictions section can be counted as
  a confidence, and a prediction phrased entirely in words ("almost certainly")
  carries no numeric confidence and is not counted. Both directions are visible in
  `judge/test_contract.py`. Compliance is a *contract* measure, not a quality
  measure, and is never mixed into a rubric score.
