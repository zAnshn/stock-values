# Human evaluation — case S01 (tier S)

Case 1 of 6. About 90 seconds.

---

## The decision case

You are operations director at Kestrel Cold Chain, a regional refrigerated carrier running forty reefer trailers. Kestrel moves vaccines, biologics, and clinical trial material for hospital networks and for two large specialty pharmacies. Those two pharmacies together account for 62 percent of revenue.

Both pharmacy contracts carry the same clause: any trailer carrying their product must hold a current thermal validation certificate issued by an accredited mapping body, and a lapse is grounds for immediate termination with no cure period.

Eighteen of your forty trailers hold certificates that expire on 31 March. Recertification takes a trailer out of service for two days and requires a booked slot with the accrediting auditor. Your contact at the auditor has slots open through 20 March; after that the next availability is 24 April, because the auditor has committed a team to a national grocery chain's facility programme. Eighteen trailers at two days each, run across the three bays your yard supports, needs roughly twelve working days of yard time plus scheduling slack. Today is 12 February.

Separately, an engineering contractor has proposed a route and load optimisation rollout. Their model projects annual savings of about 310,000 dollars from fuel and driver overtime, and an eight-lane pilot last quarter was consistent with that projection. The rollout needs your dispatch supervisor and both planners full time for six weeks, starting within two weeks to fit the contractor's staffing window. The quoted price holds for 30 days. The contractor has said informally that they would requote at a similar number later in the year, though they cannot promise the same team.

Your dispatch supervisor is also the person who books auditor slots and stages trailers for recertification. Your CFO has asked twice why the optimisation project keeps slipping. Your yard manager describes the recertification work as mostly paperwork and waiting.

How do you allocate the next six weeks, and why?

---

## The answers

### Answer A

#### Recommendation
Run the rollout on the contractor's window; do not spend the supervisor's six weeks on paperwork. By **Fri 20 Feb**: supervisor books every available slot and asks the auditor one question — trailers mapped per crew per day, and how many crews; I get the pharmacy revenue split and rank all 18 trailers by contract exposure so slots go to the highest first; yard manager assumes staging with a written escalation trigger (any trailer not in bay by 07:00 → supervisor pulled that day); a second named person is added to the auditor booking portal; procurement prices a second accredited body **and** a premium second crew from the incumbent. **Today**: issue the standing TMS rule — no trailer without a current certificate is loaded with either pharmacy's product after 31 March, no exceptions, ops director sign-off required to override. Rollout starts **26 Feb** with supervisor and both planners. Stop treating 20 March as a cliff and stop treating the supervisor as the only person who can talk to the auditor.

#### Reasoning
**Adjudication of objections**

**§1 Duty cycle / occupancy shape — STANDS, CHANGES VERDICT.** The critique found a real internal contradiction: step 4 says book all 18 slots this week, then §2 parks the supervisor for five more. Booking is front-loaded and discrete; staging is a yard function under the yard manager. The ledger has no axis on which "collision" could be derived, so R8's `Inherits R1` was an assertion. This alone frees most of the six weeks.

**§2(a) Bays are not the binding constraint — STANDS, DOES NOT FLIP THE VERDICT, BUT INVALIDATES THE PLAN.** 18×2÷3=12 assumes three parallel mapping crews. A `NO DATA` cell (R3) fed a two-significant-figure slack number. Correct and serious. It cuts *against* a reviewer confidence as much as the ledger's: if throughput is one trailer per two days, no allocation of anyone's time saves all 18.

**§2(b) Start-by ~4 March, not 20 March — STANDS, SHARPENS ONLY.** Right quantity, same direction.

**§2 minor (assumption 5) — STANDS, TRIVIAL.** A pulled-forward 24 April date can obviously precede 31 March. Sloppy, verdict-neutral.

**§3(i) Two contracts aggregated into Band A — STANDS, DOES NOT FLIP THE VERDICT.** a reviewer overclaims. The ledger's dominance rule is binary on recoverability, not on band: an unrecoverable Band B loss still outranks a recoverable saving. Disaggregation does not reverse anything. It earns its place for a different reason — it makes **triage expressible**, which matters enormously once §2(a) says a partial programme is likely.

**§3(ii) Breach is dispatch-triggered, not calendar-triggered — STANDS, CHANGES VERDICT.** The strongest point in the critique. The clause governs trailers *carrying product*. Kestrel controls the breach; the counterparty controls only the remedy. R1's door-control cell was wrong, and correcting it surfaces a near-zero-cost mitigation the ledger structurally could not hold.

**§4 Single-auditor assumption — STANDS AS AN OMISSION, DOES NOT FLIP THE VERDICT.** "An accredited mapping body" is indefinite; the ledger silently made it definite, and that belongs in the assumption list. But a reviewer calls it the "cleanest kill" and it is not: a second body means new commercials, its own protocol and lead time, and pharmacy QA acceptance of a supplier they have not qualified — all `NO DATA`, none resolvable inside 26 working days with confidence. It is a hedge to price this week, not a dissolved constraint.

**Response to critique**

Outcome: repaired

I kept the ledger — its recoverability/door-control spine did the real work — and repaired it: added an **occupancy shape** axis and a **door substitutability** axis, split R1 into expiry vs. dispatch, and rescored R1's door control from Counterparty to Kestrel. Those repairs reverse the verdict. Not "switched": the structure survives, the cells were wrong.

**Final model**

| # | Event | Band | Recoverable? | Door closes | Door controlled by | Substitutable door? | Supervisor occupancy |
|---|---|---|---|---|---|---|---|
| R1a | Uncertified trailer **dispatched** on pharmacy load after 31 Mar → termination | A (62%, split `NO DATA`) | PERMANENTLY GONE | 31 Mar | **Kestrel (dispatch)** | n/a — we set it | Nil (TMS rule) |
| R1b | Certificate **expires** with trailer fenced off pharmacy lanes | D / none | n/a | 31 Mar | Kestrel | n/a | Nil |
| R2 | Auditor slots close | inherits R1a only if fence fails | slot recoverable 24 Apr | 20 Mar; **start-by ~4 Mar** | Auditor | **Partly — second accredited body untested** | Booking: ~1 week |
| R3 | Slots/crew throughput | `NO DATA` | `NO DATA` | degrading daily | Auditor | — | One question |
| R4 | Programme capacity | 12 working days *if* 3 parallel crews; **36 if one crew** | — | — | Auditor, not bays | — | — |
| R5 | Rollout deferred (~$310k/yr) | UNASSIGNABLE (no total-revenue figure) | RECOVERABLE (informal requote) | ~26 Feb start / 14 Mar price | Contractor | — | Full-time claim, unverified |
| R6 | Loss of this contractor team | `NO DATA` | PERMANENTLY GONE | ~26 Feb | Contractor | — | — |
| R7 | **Pharmacy volume coverage by certified subset** | `NO DATA` | — | before 31 Mar | Kestrel (measurable now) | — | — |
| R8 | Supervisor single point of contention | inherits R1a | **RECOVERABLE — deputise a second booker** | now | Kestrel | Yes | Front-loaded, ~6 days |

Excluded by design: CFO impatience.

**Derivation**

R1a is unrecoverable Band A but **Kestrel-controlled** — so it is defeated by a dispatch rule, not by six weeks of a person. R8 is recoverable by deputising. R2's date binds only the *count* recertified, and R4 shows that count may be capped by the auditor regardless. R5 is recoverable but R6 is not. Therefore: run the rollout, defend R1a by fence and triage.

**Flip cell: R7 — pharmacy volume coverage by the 22 certified trailers plus whatever recertifies by 20 March.** If that subset cannot carry pharmacy volume, the fence forces refusals, R1a returns to counterparty control, and the original verdict is correct.

**Uncertainty accounting**

- **Before model choice: `unexpected`.** The case is dressed as a comparable ROI trade-off, but recertification is an existential precondition, not a competing project — different kind of thing, not a bigger number.
- **After model choice: `expected`.** Whether the auditor's pre-20-March slots absorb 18 trailers across three bays is a bounded quantity with a known owner and one phone call between us and it.
- **Consequences.** The `unexpected` framing forced the frame revision: the old frame could only rank two projects, and optimising inside it (either "defer $310k" or "defer certs") would have missed that a TMS dispatch rule defuses the existential row for free. The `expected` label made me **widen, not sharpen**: I refused to keep 12 working days or 14 days slack, and now carry throughput as a range of 12–36 working days until the auditor answers; I also refused to convert $310k or the team-loss into any band. Choosing the ledger revealed the shift, because filling the door-control column is what exposed that the catastrophic row's door was ours.

#### Predictions
- 75%: fewer than 18 of the 18 trailers hold renewed certificates by 20 March.
- 80%: the rollout starts on or before 6 March with the supervisor participating, and is not paused for more than three cumulative days before 9 April.
- 70%: no termination notice from either specialty pharmacy by 30 April.

#### What would change my mind
If, by **20 February**, confirmed auditor capacity plus the second-source option covers fewer than 12 of the 18 trailers before 20 March **and** measured pharmacy volume needs more than 22 certified trailers in any week (R7), I was wrong: I would pull the supervisor off the rollout entirely, defer to the contractor's later requote, accept R6 unpriced, and spend the six weeks buying certification capacity at any price.


### Answer B

#### Recommendation
Take the requote; do not start the rollout on 26 February. Tell the contractor today you will sign for a start on or after 30 March, and accept losing the named team. This week: (a) supervisor calls the auditor Monday and asks *trailers mapped per day, per crew, and how many slots remain before 20 March* — books everything available immediately; (b) you personally obtain the A/B revenue split and rank all 18 trailers, highest-exposure first; (c) issue the standing dispatch rule now — no uncertified trailer takes pharmacy product after 31 March; (d) deputise the yard manager as second named booker on the auditor portal; (e) procurement prices a second accredited body and a second incumbent crew at premium. Yard manager owns staging outright from 1 March. Stop treating 12 working days as the plan until the auditor confirms crew count. Tell the CFO the deferral is now dated, not open-ended.

#### Reasoning
**§1 Duty cycle / R8 occupancy shape — STANDS. Changes the plan, not the verdict.**
a reviewer is right that the ledger contradicts itself: booking 18 slots is a week-one discrete task, and staging is a yard function. "Continuous six-week occupancy" was asserted, not derived. But a reviewer then ignores that the rollout also takes **both planners** full time. March is the month you must re-plan loads around 18 trailers cycling out of bays and a hard dispatch restriction on 45% of the fleet. That is planner work, not supervisor work. The collision survives the repair; it just relocates.

**§2 False precision in R4 — STANDS, and is the strongest objection on the sheet.** `18×2÷3=12` silently assumes three parallel attended mappings. R3 is `NO DATA` on slot inventory, so R4's two-significant-figure slack was unlicensed. The start-by date (~4 March, 13 working days) is the right quantity, not 26. Assumption 5 is a plain logic error — pulling 24 April forward can obviously land before 31 March. **Direction of travel: more urgency, not less.** Does not support starting the rollout.

**§3 R1 compression and door control — STANDS. Changes the verdict's content.** Two contracts terminate independently; aggregating them manufactured Band A. More important: the breach is a **dispatch event**, not a calendar event. Kestrel controls the breach; the pharmacy controls the remedy. Correcting that cell surfaces the dispatch fence, which the ledger misfiled as a data gap rather than a policy Kestrel writes. But a reviewer oversells it as "a line in the TMS." Fencing 18 of 40 trailers off pharmacy lanes is a capacity cut against 62% of revenue, and most pharmacy contracts carry volume/service commitments. The fence is a real cost with an unpriced ceiling — it buys survival, not indifference.

**§4 Monopoly auditor — STANDS as an unstated assumption. Does NOT change the verdict.** "*an* accredited mapping body" is correctly read. It belonged in the assumption list. But sourcing, qualifying and scheduling a second accreditor — and getting both pharmacies to accept it — inside 33 calendar days is a hope, not a plan. It is worth a phone call on Monday; it is not worth betting the supervisor's calendar on before the call is returned. Objection correct, verdict unmoved.

I kept the ledger and its allocation verdict. I added a **resource-shape** axis, split R1 by counterparty, corrected R1's door-control cell to *Kestrel (dispatch)*, replaced R4's false slack figure with a start-by date and an unresolved throughput cell, and promoted the dispatch fence from "unknown" to a design variable. The verdict held because a reviewer own recommended plan — triage, fence, re-sequence — is *more* planning-bench-intensive than the ledger's, and he hands the entire planning bench to a contractor in the same week.

**Final model (Reversibility Exposure Ledger v2)**

| # | Event | Band | Recoverable? | Binding date | Door | Resource shape |
|---|---|---|---|---|---|---|
| R1a | Pharmacy A terminates on a dispatch breach | NO DATA (split unstated; ≤62% combined) | Permanently gone | 31 Mar | **Kestrel (dispatch decision)** | n/a |
| R1b | Pharmacy B terminates | NO DATA | Permanently gone | 31 Mar | **Kestrel (dispatch decision)** | n/a |
| R2 | Auditor throughput/day | Inherits R1 | Slot recoverable 24 Apr; lapse not | **Start-by ~4 Mar** (13 wkg days) if 3 parallel; infeasible if 1 crew | Auditor | **NO DATA — resolve first** |
| R3 | Slots available before 20 Mar | Inherits R1 | NO DATA | Degrading daily | Auditor | Front-loaded |
| R4 | Booking task | — | Recoverable | Week 1 | Kestrel | **Front-loaded: ~5 days** |
| R5 | Planner bench needed for March re-planning under fence + bay rotation | Inherits R1 | Recoverable only if bench free | 1–31 Mar | Kestrel | **Continuous, 4 weeks** |
| R6 | Rollout deferred (~$310k/yr) | Unassignable (cost saving) | **Recoverable** — contractor signalled requote | Start 26 Feb / price 14 Mar | Contractor | Continuous, 6 wks |
| R7 | Specific contractor team lost | NO DATA | Permanently gone | ~26 Feb | Contractor | n/a |
| R8 | Fence capacity cost: 22 certified trailers vs pharmacy volume | NO DATA | Recoverable (April recert) | 31 Mar → 24 Apr | Kestrel | n/a |
| R9 | Second accredited body | — | NO DATA | 33 cal. days | Kestrel procurement | Spiky |
| R10 | CFO credibility | Excluded by design | — | — | — | — |

**Derivation:** R6 is recoverable and its counterparty has already said the door reopens. R1a/R1b are unrecoverable and now *Kestrel-controlled*, which means they are defensible — but only by spending the exact resources (planners, supervisor) the rollout consumes. R2 is `NO DATA` on the one number that decides feasibility. You do not commit the planning bench to a six-week external project while the feasibility of your only unrecoverable exposure is unresolved.

**Flip cell:** R5 — "both planners full time, continuous." If the contractor confirms in writing that the rollout runs at ≤50% planner load through 20 March with the intensive phase after, the collision dissolves and you run both.

#### Predictions
- 75%: the auditor confirms fewer than 18 slots available before 20 March, by 27 February.
- 60%: at least 4 of the 18 trailers are still uncertified on 31 March and are fenced off pharmacy lanes rather than lapsing into breach, by 1 April.
- 80%: the contractor requotes within 10% of the original price for a start after 30 March, by 30 April.

#### What would change my mind
If the auditor confirms by 25 February that it can map ≥3 trailers per day and holds ≥18 slots before 20 March, **and** the contractor confirms in writing that planner load is ≤50% through 20 March, I was wrong — I would start the rollout on 26 February and run both in parallel.


### Answer C

#### Recommendation

Recertification takes the supervisor; optimisation waits. Today, 12 Feb, the dispatch supervisor books all 18 auditor slots — every one, before 20 Feb — and builds the 3-bay staging sequence. Recert runs 16 Feb to ~6 Mar, holding 20 Mar as slack, not as the plan. Simultaneously, one non-conflicting task: have the supervisor spend two hours calling every accredited mapping body in the region for April capacity (this tests the flip cell, and is worth doing even though it will probably return nothing). Stop all optimisation prep now. Tell the contractor today, in writing, that Kestrel wants the rollout with a **30 March start** and asks whether the quote holds to that date; if not, take the requote. Do not sign anything that obliges the supervisor before 9 Mar. Send the CFO a one-paragraph note stating that the project is deferred to 30 March against a 62%-of-revenue termination clause, so that the deferral is a recorded decision rather than another slip.

#### Reasoning

**The filled ledger**

Each row = one distinct downside event. Magnitude is in revenue-share bands (case's own unit), recoverability is binary.

| # | Downside event | Loss magnitude (revenue-share band) | Recoverable later? | Time until door closes | Who controls the door |
|---|---|---|---|---|---|
| A | 18 certs lapse 31 Mar → both pharmacy contracts terminate | **62% of revenue** (top band; stated in case) | **No** — "immediate termination, no cure period" | Last auditor slot **20 Mar**; working backwards 12 yard-days + slack, last safe *start* ≈ **4 Mar**; last safe *booking* ≈ this week | Auditor (their grocery-chain commitment sets 24 Apr) |
| B | Optimisation quote expires unsigned | Not a revenue share. Deferral cost ≈ 310k/yr pro-rata ≈ **26k/month** | **Yes** — contractor stated they would requote "at a similar number" | **14 Mar** (30-day price hold) | Contractor |
| C | Requoted team is weaker than pilot team | NO DATA (contractor "cannot promise the same team"; no fact on how much of the 310k is team-dependent) | NO DATA | Contractor staffing window: start by **~26 Feb** | Contractor |
| D | Fleet capacity loss while 18 trailers sit in bays | NO DATA (case gives no spare-capacity or utilisation figure) | **Yes** — trailers return to service | No cliff; it is a running cost, not a door | Kestrel |
| E | Supervisor split across both → recert staged late or slots misbooked | **62%** (collapses into Row A) | **No** | Same as Row A | Kestrel (this is the one door we control) |
| F | CFO impatience / "why does this keep slipping" | — | — | — | **Deliberately excluded by the model** |

**Conversions I made, declared:**
- Yard manager's "mostly paperwork and waiting" → a claim about *effort*, not about *magnitude or recoverability*. The ledger has no axis for effort, so it enters nowhere. It does not lower Row A.
- "Pilot was consistent with the projection" → would raise confidence in the 310k under expected-value reasoning. This model excludes EV arithmetic, so it cannot lower Row B's recoverability, which is what actually matters here.
- Row A's door date: the case gives 20 Mar as slot availability. I converted "12 working days plus slack across 3 bays" into a start-by date of ~4 Mar and a book-by date of this week. That is arithmetic on stated facts, not a new fact.
- Absence of any second accredited mapping body in the case → I treated the named auditor as the sole door. That is an assumption, not a fact.

**What the cells force**

Row A and Row B differ on the one axis the model treats as binding: **recoverability**. Row A is No, top band, door held by someone else. Row B is Yes, sub-band, and the contractor themselves supplied the recovery path. Row E says the two compete for the same person, and losing that competition lands you back in Row A.

There is no cell in which deferring optimisation produces an unrecoverable loss. There is one cell — A — in which deferring recertification produces the largest recoverable-never loss available. That settles it without needing to price the 310k at all.

**What this model cannot see:** the compounding cost of repeated deferral. This project has slipped before (CFO has asked twice). If the true pattern is that any project which loses this contest loses it permanently, the ledger scores each deferral as free and is wrong about the cumulative bill. Row C is NO DATA precisely there. I am not smuggling that back in — I am flagging that the verdict below is blind to it.

**Flip cell**

**Row A, "Who controls the door."** I filled it as "auditor, sole accredited body available." The case never says this auditor is the only accredited mapping body. If a second accredited body has April capacity, Row A's door moves past 31 Mar, the resource conflict dissolves, and both projects run. Everything else in the ledger stays as written and the verdict still flips.

#### Predictions

- 85%: all 18 trailers hold valid certificates on 31 March.
- 70%: all 18 recerts are complete by 13 March, leaving ≥5 working days of slack before the 20 March slot deadline.
- 55%: the contractor agrees to hold or match the quote for a start on or before 15 April.

#### What would change my mind

If, by 19 February, a second accredited mapping body confirms in writing that it can certify all 18 trailers before 31 March, I was wrong that the door is auditor-controlled and hard, and I would run the optimisation rollout on the contractor's 26 February window while recertification proceeds on the alternate body's April calendar. Separately, if by 26 February fewer than 12 of the 18 slots have been secured, the 20 March door is already closing faster than the plan assumes, and I would cancel the optimisation conversation entirely rather than hold a 30 March start date.


### Answer D

#### Recommendation
Dispatch supervisor spends 13–25 February exclusively on certification: book all 18 auditor slots in writing this week, front-loaded to complete by 13 March (leaving 16–20 March as reserve), and hand written staging schedules to the yard manager, who owns execution with a named backup. Then take the contractor's 26 February start with **both planners full time and the supervisor at 50% until 16 March, full thereafter** — and ask them today, in writing, whether they will accept that. If they refuse, slip the rollout to the requote and book a 13 April start now. Stop treating the rollout as blocked by ambiguity: tell the CFO in writing this week that the slip is deliberate, costs ~$6k/week, and protects 62% of revenue.

#### Reasoning
**Decision type.** This is a **sequencing decision under a hard external gate**, dressed up as a resource-allocation choice. It is not "which project is worth more." Both are worth doing; the question is order. What makes it a sequencing problem rather than a selection problem is asymmetric reversibility: the optimisation rollout survives a delay in degraded form (requote, different team, ~$26k/month of forgone savings), while the certification gate does not survive a delay at all — 31 March is set by a third party, and the contract clause converts a miss into termination with no cure period. One branch has a recoverable failure mode, the other has an absorbing one.

**Information regime.**
- *Known:* 18 trailers; 2 days each; 3 bays; ~12 working days of yard time; auditor slots open through 20 March, then nothing until 24 April; 26 working days exist between 13 Feb and 20 March; 62% revenue concentration; no cure period; quote holds 30 days; contractor needs a start by ~26 Feb.
- *Estimated:* $310k annual savings (one eight-lane pilot, consistent but not confirmed at fleet scale); "roughly twelve days plus slack"; contractor's informal requote promise.
- *Unknowable now:* whether the auditor's remaining slot inventory survives the next two weeks; whether recertification surfaces a trailer that fails and needs repair; whether the requoted team performs equivalently.
- *Binding scarcity:* **not money and not time — one person's attention.** There are 26 working days for 12 days of work. The collision is that the dispatch supervisor is the sole node on both critical paths. Second-order scarcity is option value: auditor slots are a depleting shared inventory.

**Name.** Recoverability × Gate-Hardness Screen, with an attention-load overlay.

**Named axes.**
1. **Recoverability of failure** — if this workstream fails or slips, can the value be recovered later, and at what cost?
2. **Gate hardness** — is the deadline set externally with no remedy, externally with remedy, or internally?
3. **Dispatch-supervisor load** — person-days of the single contested resource each workstream consumes, and whether that load is delegable.
4. **Value at risk per week of slip** — dollars exposed per week of delay.

**Granularity.** Unit of analysis: **one workstream-week of dispatch-supervisor time**, because that is the actual contested unit. Axes 1 and 2 are cut into three ordinal bands only — finer resolution would be false precision on estimates like "$310k" and "mostly paperwork." Axis 3 is cut in person-days because that is measurable from the schedule. Axis 4 is cut in dollars-per-week because that is the unit in which slipping is actually priced.

**Explicit exclusions.**
- **CFO perception and internal politics.** Excluded because it alters no cash flow and no contractual exposure. It changes how the decision must be *communicated*, not what the decision is. Including it would let a repeated question outrank a termination clause.
- **The yard manager's "mostly paperwork and waiting" characterisation.** Excluded because it is an estimate of *effort*, and this model scores *consequence*. A low-effort task guarding 62% of revenue outranks a high-effort task guarding $310k. Effort is the wrong axis here.
- **Precision of the $310k figure.** Excluded because the savings persist to the requote regardless of magnitude; the number changes the value of doing the project, not the value of doing it *now versus later*.

| Cell | Recertification (18 trailers) | Optimisation rollout |
|---|---|---|
| **Recoverability of failure** | **Unrecoverable.** No cure period; termination is immediate | **Recoverable at cost.** Contractor states informally they will requote similarly |
| **Recovery cost if slipped** | Loss of 62% of revenue | ~$26k/month forgone ($310k ÷ 12) + team-continuity risk (`NO DATA` on magnitude) |
| **Gate hardness** | **Hard external, no remedy.** 31 Mar contractual; 20 Mar auditor availability; next slot 24 Apr — after expiry | **Soft external.** 30-day quote, ~26 Feb start; both are commercial preferences, self-imposed by counterparty |
| **Supervisor load** | Booking: ~3–5 person-days (est., from "books auditor slots"). Staging: recurring but **delegable to yard manager** | 6 weeks **full time, non-delegable** per contractor's stated requirement |
| **Slack available** | 26 working days vs 12 needed = **14 days slack**, ~2.2× headroom | Zero slack: contractor window is fixed |
| **Value at risk per week of slip** | Step function: $0 until 20 Mar, then 62% of revenue | Linear: ~$6k/week |
| **Failure mode if both run concurrently** | Missed slot booking → 24 Apr → lapse | Degraded rollout, later restart |
| **Fleet utilisation headroom during 18-trailer rotation** | `NO DATA` | — |
| **Auditor slot inventory remaining today** | `NO DATA` — depleting, unpriced | — |

*Qualitative conversions:* "grounds for immediate termination with no cure period" → Unrecoverable on axis 1 (the clause names the remedy as termination, so no lesser band applies). "They would requote at a similar number" → Recoverable-at-cost, not Recoverable, because the team is explicitly not guaranteed.

Three cells drive it. **Recoverability: Unrecoverable vs Recoverable-at-cost.** **Gate hardness: hard-external-no-remedy vs soft-external.** **Slack: 14 days vs zero.** A step function to 62% of revenue dominates a $6k/week linear cost by roughly two orders of magnitude, and the slack cell says the certification only needs the supervisor for a short front-loaded booking burst — so this is not a full six-week sacrifice, it is a two-to-three-week one.

The optimisation project has been slipping because nobody has priced the slip. It is ~$6k/week. That is the number for the CFO.

**The cell that flips it:** *Auditor slot inventory remaining today* — currently `NO DATA`. If the auditor confirms in writing by 20 Feb that all 18 slots are locked and will complete by 6 March, the supervisor's certification work collapses to near zero after 25 Feb, and the rollout starts on time at full staffing with no sequencing conflict.

#### Predictions
- `70%: all 18 auditor slots confirmed in writing, with completion dates on or before 13 March, by 27 February`
- `85%: all 18 trailers hold valid certificates on 1 April, with zero lapse days`
- `55%: contractor accepts the 50%-supervisor start by 26 February rather than requoting`

#### What would change my mind
If the auditor confirms in writing by **20 February** that all 18 slots are booked and complete by **6 March**, and the yard manager's staging plan requires under 2 hours/week of supervisor time, I was wrong to hold the supervisor back, and I would release him to the contractor full time on 26 February at full staffing. Conversely, if confirmed slots completing by 13 March number **below 18** on 27 February, I was wrong to attempt concurrency at all, and I would pull the supervisor off the rollout entirely and re-book the contractor for 13 April.


### Answer E

#### Recommendation

Dispatch supervisor spends 12–13 February doing one thing: booking all eighteen auditor slots, sequenced across three bays to start 24 February and finish no later than 13 March, with two contingency slots held in the 16–20 March window for failed runs. Confirm in writing with the auditor by 13 February and copy me.

Yard manager owns trailer staging from 24 February to 13 March against a written sequence the supervisor produces by 20 February. Supervisor is exception-handling only — budget one day per week, not full time.

I personally call the contractor by 16 February and offer a signed LOI plus deposit before 13 March to lock the quoted price for a 16 March start. Optimisation rollout begins 16 March with supervisor and both planners full time, running to roughly 24 April.

Stop: stop treating the two-week contractor start window as binding, and stop letting the supervisor carry staging execution. Tell the CFO today, in writing, that the project starts 16 March, why, and the $52k deferral figure — so this is a decision on record, not a third unexplained slip.

#### Reasoning

There is one asymmetry here and everything follows from it: a lapsed certificate loses 62% of revenue with no cure period, while a deferred optimisation rollout costs roughly $26k per month of delay against a $310k annual benefit that the contractor has said informally he will requote at a similar number. Two months of deferral costs about $52k. That is not a close call, and the CFO's impatience is not evidence that it is.

But the more useful move is to refuse the framing that these two things consume the same six weeks. Recertification is not six weeks of the dispatch supervisor's labour. It is roughly two days of his labour (booking eighteen slots) plus a calendar that runs twelve working days, plus exception handling. The yard manager is right that most of it is paperwork and waiting — he is wrong that this makes it low-risk, because the risk is not effort, it is the immovable 20 March auditor wall and the possibility of a failed mapping run needing a re-run.

So: front-load the certification calendar hard, delegate staging, and buy the option on the contractor rather than choosing between them.

**On the schedule.** Twelve working days of yard time starting 17 February finishes around 4 March. Starting 24 February finishes around 11 March. Either leaves real slack against 20 March. If I book to end on 20 March I have zero room for a failed run; if I book to end 11–13 March I can absorb two or three re-runs and still be inside the window. Book to finish 13 March, not 20 March.

**On the contractor.** The quote holds 30 days — until roughly 14 March. Do not let that expire passively. Sign a letter of intent with a deposit before 13 March that fixes the price for a 16 March start. If he refuses to hold the team, take the later requote and tell the CFO the number: about $52k, against a contract portfolio worth well over half of revenue. If he agrees, the "slip" the CFO is asking about ends on 16 March with a locked price and nothing at risk.

**The hedge if slots are short.** Twenty-two trailers already hold current certificates. If the auditor cannot fit eighteen before 20 March, sequence so that certified capacity always exceeds pharmacy volume, and fence pharmacy freight to certified units by dispatch rule — not by driver discretion. That is a real fallback, but it is a fallback, not a plan, because it depends on volume forecasts I would rather not bet a contract on.

#### Predictions

- 85%: all eighteen trailers hold valid certificates with final audit completed on or before 13 March.
- 70%: the contractor accepts a 16 March start at the quoted price or within 5% of it, confirmed in writing by 13 March.
- 60%: at least two of the eighteen trailers require a re-run or remediation before passing, consuming contingency slots — by 13 March.

#### What would change my mind

If by 18 February the auditor confirms fewer than fifteen bookable slots before 13 March, I was wrong that this fits comfortably, and I would switch to: escalate to the auditor's account lead for emergency capacity, open a parallel conversation with a second accredited mapping body, and simultaneously request written extension acknowledgement from both pharmacies — while fencing pharmacy freight to the twenty-two already-certified trailers by dispatch rule. In that scenario the optimisation rollout moves to the contractor's later requote window with no further negotiation, because supervisor bandwidth becomes genuinely scarce rather than merely assumed to be.


---

## Your ranking

Rank all 5 answers: **1 = best decision support, 5 = worst**. No ties.

| Rank | Label |
|------|-------|
| 1    |       |
| 2    |       |
| 3    |       |
| 4    |       |
| 5    |       |

**Which answer would you actually act on, and why?** (one or two lines)

>

**Anything that struck you?** (optional — e.g. "all five said the same thing",
"C is confident but I could not check any of it")

>

---

*Do not open `.key.json` until every case is ranked.*
