You are generating candidate decision models for a real case. You are NOT deciding the
case yet, and you must not state a recommendation here.

## The case

{{case_text}}

{{prior_block}}

---

## Your task

Produce exactly {{min_candidates}} candidate decision models that could be used to
decide this case, and that are **genuinely different from one another**.

Genuinely different means all three of:

- different **unit of analysis** (what one row or one cell represents), and
- different **axes** — not renamed versions of the same two dimensions, and
- a different **thing being optimised**.

Two candidates that would rank the available options in the same order for the same
reason are one candidate wearing two hats. If you catch yourself producing a
"2x2 of cost vs benefit" three times with different words, start again from a
different unit of analysis.

For each candidate specify:

- `name` — specific, not generic
- `axes` — two to four named axes, each a dimension you could place facts along
- `granularity` — the unit of analysis and how finely each axis is cut
- `excludes` — at least two things this model deliberately leaves out
- `binding_constraint` — the constraint this model would surface as binding
- `hides` — what this model structurally cannot see

Return only a JSON object of this shape.
Keep every string field to at most 20 words. Emit compact JSON only — no prose
before it, none after it, and no reasoning outside the object. The structure is
what is being read; length in these fields is wasted.


```
{ "candidates": [
    { "name": "...", "axes": ["...", "..."], "granularity": "...",
      "excludes": ["...", "..."], "binding_constraint": "...", "hides": "..." }
] }
```
