The uncertainty in this case has been classified as **`unexpected`**: the surprise is in
the frame, not inside it. That classification carries a mandatory consequence — the
frame must be revised. You are performing that revision now.

## The case

{{case_text}}

---

## The model currently chosen — the one that is being replaced

{{framework_block}}

---

## Why the frame is suspect

{{post_reason}}

---

## Your task

Produce a revised decision model.

Constraints on the revision, all binding:

- It must differ from the current model on **at least one named axis or on its unit of
  analysis**. A rename is not a revision.
- It must give a cell to the thing the old frame could not see.
- **Within-frame optimisation is forbidden here.** Tightening an estimate, adding a
  sensitivity case, widening a range, splitting a cell in two, or adding a caveat are
  all within-frame moves. If your revision consists of those, you have not revised the
  frame and you must start again.
- It must state its own exclusions — at least two — so the new frame is as attackable
  as the old one.

Return only a JSON object of this shape.
Keep every string field to at most 20 words. Emit compact JSON only — no prose
before it, none after it, and no reasoning outside the object. The structure is
what is being read; length in these fields is wasted.


```
{ "name": "...", "axes": ["...", "..."], "granularity": "...",
  "excludes": ["...", "..."], "binding_constraint": "...", "hides": "...",
  "what_the_old_frame_missed": "one sentence",
  "revision_rationale": "why this is a change of frame and not an optimisation inside the old one" }
```
