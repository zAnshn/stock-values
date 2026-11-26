# POSTMORTEM — operational, not scientific

`results/REPORT.md` holds the verdict on the research question. This file holds what the
*machinery* got right and wrong, because that is the part worth reusing.

Scope: the original 5-rung ablation plus the 8-candidate procedure validation programme
that grew out of it. 15,126 billed model calls, 10,720 cache hits, 108 cases, 7 model
rungs across 4 providers.

---

## What worked, and would be built the same way again

**The content-hash cache.** 10,720 hits against 15,126 billed calls. Every interruption,
every restart, every prompt edit cost only the cells it actually invalidated. This is the
single highest-leverage piece of the harness.

**The measured cost projection.** `--dry-run` refused to project conditions it had no
measurement for and printed `UNMEASURED` instead of a guess, marking partial totals with a
star. It was right to: the first estimates were off by 5x, and a guessed projection would
have hidden that.

**Isolation enforced mechanically, not by instruction.** Three subagents were told to stay
out of each other's data; `check_isolation.py` verified it by scanning files. Instructions
to an agent are not evidence about what it did.

**Manufacturing gates before outcome gates.** E1–E5 catch a procedure that *looks* like it
ran while carrying zero information. They caught: a classifier emitting the same value on
36/36 runs, a critic approving nothing in 36 attempts, `commitment` scoring 0.0 on 36/36,
and `HELPS` never once chosen in 536 elicitations. None of these would have been visible
in an accuracy number.

**The G1 flip probe.** ~$1, no scoring at all — just "does the decision change?". It is
the cheapest possible falsification and it would have killed two conditions of the
original spike before they cost anything.

**The anchoring control arm (A2r).** Added late, and it changed the interpretation of the
one result it touched. Without it the conclusion would have been "the computation doesn't
help"; with it, "the computation carries signal (+0.306 over a randomised verdict) but
still points the wrong way on net". A control that separates *the mechanism* from *the
act of injecting something* is worth its cost every time.

---

## What went wrong

**Two transport bugs, both silent.**
- Omitting `--system-prompt` on the Claude CLI loads its full agentic system prompt:
  37,292 context tokens instead of 184, and every answer framed as a coding agent.
  Caught by measuring, not by reading docs.
- Reasoning models spend `max_tokens` on reasoning *before* emitting content. At
  `max_tokens=40` the body came back **empty with no error**. Three model rungs were
  scored as procedure failures when they had never produced a token. The client now
  raises an explicit, diagnostic error.

**Two measurement bugs in my own gates.** The E4 faithfulness test counted cases as
failures when the baseline already sat at the target value and could not move. Fixed
twice — once for the denominator, once for the direction.

**Three saturating aggregators.** Real Options at δ=0.02 produced hurdles of 3.9–12.3
("never commit"); pre-mortem's noisy-OR over five causes cannot fall below 0.5; DQ's
`min()` over binary checks is 0.0 almost always. I had presented "code does the
arithmetic" as the safe half of the design. Code does the arithmetic **auditably**, which
is why these were found — but the formula still has to be right, and saturating
aggregators are their own failure class.

**Two writers on one output directory, twice.**
- A judging process and its own restart produced 1,085 duplicate rows, narrowing every
  confidence interval by 31–41%. Fixed with `output_lock()`.
- A delegated case-authoring agent and a generator script wrote the same corpus in
  parallel. I deleted the agent's files twice, the second time the whole directory, while
  its sub-agents were still running — so from its side the work looked lost rather than
  superseded, and it restarted. I described this as a "respawn loop"; that was wrong, and
  the avoidable part was mine: I knew about both writers, it knew about one, and I never
  told it to stand down or gave it a separate path.

**Delegation misapplied.** The case corpus was handed to an agent, which split it across
six sub-agents writing into a shared directory. The same job as a script: two minutes,
$0.60, deterministic — and it let me *assign* the feature profiles rather than hope for
variation, which is what made the 623-point extraction-accuracy measurement possible at
all. Agents earn their cost where judgement decides the outcome; the original case author
found a data leak I had missed. They are the wrong tool where the output needs a
controlled structure.

---

## Rules carried forward

1. **Always send an explicit system prompt.** 200x context reduction, and it stops the
   model answering as something it is not.
2. **Stage execution by condition when arms share cached work**, or the pairing becomes
   race-dependent — some cells paired, others not, which is worse than either choice.
3. **Resume must treat an error row as NOT done**, or failed units vanish while the run
   reports success.
4. **One writer per output directory.** Lock it, or give each writer its own path.
5. **An agent is finished when `ListAgents` shows no running children** — the parent's
   completion message says nothing about its sub-agents.
6. **Stamp provenance on generated data** (`created_by`). It is the only reason three
   silent contaminations were caught at all.
7. **Reconcile expected row counts and abort on mismatch.** Loud beats subtle.
8. **Constrain the answer schema, never the reasoning.** Grammar-constrained decoding
   deletes the parse-failure class outright and slightly *improves* accuracy at 8B.
9. **Turn reasoning off for closed-set micro-calls** and budget generously anyway.
10. **Predicting a result is not measuring it.** Two candidates were skipped on a
    mechanism prediction; both predictions were wrong in the opposite direction, and the
    conclusion survived by luck. The measurement cost $2.
