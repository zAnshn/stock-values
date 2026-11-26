You are classifying the uncertainty in a case. You are not deciding it, you are not
recommending anything, and no decision model has been chosen yet.

## The case

{{case_text}}

---

## Your task

Classify the **dominant** uncertainty as exactly one of two kinds.

- **`expected`** — known unknowns *inside* a frame. You can name the missing
  quantities, you know roughly what shape their answers take, and getting them would
  move the estimate without changing what question you are asking. The right response
  is to proceed and widen the confidence intervals.

- **`unexpected`** — a surprise that indicts the *frame itself*. Something in the case
  does not fit the story being told about it: a number that should not be possible
  under the stated model, a stakeholder acting against the incentives the frame
  assigns them, a constraint that keeps reappearing where the frame says it should not
  matter. The right response is to revise the frame, not to optimise inside it.

Diagnostic question, and answer it before you classify: **is there a fact in this case
that does not fit the story the case tells about itself?** If yes, that fact is
evidence for `unexpected` — name it. If the only gaps are quantities that nobody has
measured yet, that is `expected`.

Do not default to `unexpected` because the case feels hard, and do not default to
`expected` because a frame is convenient. Pick the one the evidence supports.

Return only a JSON object of this shape.
Keep every string field to at most 20 words. Emit compact JSON only — no prose
before it, none after it, and no reasoning outside the object. The structure is
what is being read; length in these fields is wasted.


```
{ "uncertainty_class": "expected",
  "dominant_uncertainty": "one sentence naming the specific uncertainty",
  "evidence": "the specific fact in the case that drove the classification",
  "consequence": "what this classification means you must do differently" }
```
