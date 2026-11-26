You are re-classifying the uncertainty in a case, now that a decision model has been
chosen for it. You are not deciding the case and you must not recommend anything.

## The case

{{case_text}}

---

## The decision model that was chosen

{{framework_block}}

---

## The classification made before the model was chosen

`{{pre_class}}` — {{pre_reason}}

---

## Your task

Choosing a model is itself evidence. Committing to axes forces facts into cells, and
some facts resist. Re-classify the **dominant** uncertainty now, using the same two
kinds:

- **`expected`** — the case's unknowns fit inside this frame. Every important fact has
  a cell it belongs in, even if that cell's value is unknown. Proceed and widen the
  confidence intervals.

- **`unexpected`** — the frame is the problem. A fact that matters has no cell. A cell
  that the frame says is central turns out to be empty or irrelevant. The model's
  declared exclusions exclude exactly the thing this case turns on. Revise the frame;
  do not optimise inside it.

Answer these before you classify:

1. Which important fact from the case has **no cell** in this model?
2. Which of this model's axes turns out to be **empty or irrelevant** for this case?
3. Does the model's exclusion list exclude the thing this case actually turns on?

If the answer to any of those is substantive, that is evidence for `unexpected`.

You may reach a different classification than the pre-choice one. Changing your mind
here is the point of asking twice; agreeing with it out of consistency is not.

Return only a JSON object of this shape.
Keep every string field to at most 20 words. Emit compact JSON only — no prose
before it, none after it, and no reasoning outside the object. The structure is
what is being read; length in these fields is wasted.


```
{ "uncertainty_class": "unexpected",
  "dominant_uncertainty": "one sentence",
  "evidence": "the specific fact or empty cell that drove the classification",
  "changed_from_pre": true,
  "consequence": "what this classification means you must do differently" }
```
