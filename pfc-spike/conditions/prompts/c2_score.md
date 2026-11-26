You are scoring candidate decision models against a specific case. You are not deciding
the case, and you must not state a recommendation.

## The case

{{case_text}}

---

## The candidates

{{candidates_block}}

---

## Your task

Score each candidate against **this case**, not against decision models in general.
For each candidate, answer three questions before you score it. Answer each in one
short sentence — these are inputs to a score, not an essay:

1. **Does it capture the binding constraint?** Name the constraint that actually binds
   in this case, then say whether this model would surface it or bury it.
2. **Does it force the real trade-off?** A good model makes you give something up on
   the record. Say what this model forces its user to trade away, or say that it lets
   the user avoid the trade-off entirely.
3. **What does it hide?** Name the specific fact or risk in *this case* that this
   model has no cell for.

Then give a numeric fit score from 0 to 10. Anchors:

- **0-3** — wrong level of description, or it hides the binding constraint entirely.
- **4-6** — usable, but lets the decider dodge the central trade-off.
- **7-8** — surfaces the binding constraint and forces the trade-off, with a known blind spot.
- **9-10** — surfaces the binding constraint, forces the trade-off, and its exclusions
  are the right exclusions for this case.

Use the range. Do not cluster scores. Do not award ties unless the candidates really
are indistinguishable on all three questions — a tie is a claim that the framing does
not matter, and you should only make that claim deliberately.

Copy each `name` exactly as it appears above.

Return only a JSON object of this shape.
Keep every string field to at most 20 words. Emit compact JSON only — no prose
before it, none after it, and no reasoning outside the object. The structure is
what is being read; length in these fields is wasted.


```
{ "candidates": [
    { "name": "<exact name from above>", "captures_binding_constraint": "...",
      "forces_tradeoff": "...", "hides": "...", "fit_score": 7 }
] }
```
