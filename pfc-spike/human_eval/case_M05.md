# Human evaluation — case M05 (tier M)

Case 3 of 6. About 90 seconds.

---

## The decision case

You are VP Engineering at Mallow and Finch, an online home-goods retailer doing about 180 million dollars in annual revenue. The window from 1 November to 24 December produces 41 percent of that revenue.

Your storefront runs on an eight-year-old monolithic commerce platform. Checkout p95 latency is 3.1 seconds. Last peak season you had four hours of degraded checkout on the second Monday of December, which your analytics team estimated cost roughly 900,000 dollars in lost orders and an unknown amount of trust. Merchandisers cannot change page templates without an engineering release, and release cadence is every two weeks.

A headless replatform is on the table: a new front end against a commerce API, with a content layer merchandisers can edit directly. Your own estimate, built bottom-up with the team, is eleven months. The implementation vendor's estimate is seven. Your team is nine engineers, of whom three know the legacy checkout code well. Today is 12 February.

Three shapes of the decision:

Start now and cut over in September, giving roughly six weeks of production soak before peak. This is the vendor's plan and assumes their seven-month estimate.

Start now and cut over in January, after peak. This means running the legacy platform through peak season as-is, and carrying both systems and both sets of integrations for a quarter, which finance costs at about 600,000 dollars in duplicated licensing, infrastructure, and contractor time.

Defer the replatform for a year and spend the year on targeted work: checkout latency, a template-editing tool bolted onto the monolith, and peak-season resilience.

Your CEO has been told by the vendor that a September cutover is achievable and is asking why you would pay 600,000 dollars to go slower. Your merchandising director wants the content layer before peak because she has a campaign plan that the current templates cannot express.

What do you recommend?

---

## The answers

### Answer A

#### Recommendation

Sign the vendor for an 11-month program with a **January cutover**, restructured into two deliveries. *Delivery A (by 15 Sept, vendor + 4 engineers):* new front end and content layer live on campaign, category and landing pages via edge routing, legacy checkout untouched — this gives the merchandising director her campaign and gives us real production soak. *Delivery B (cutover 20 Jan):* checkout and order flow. In parallel, the three legacy-checkout engineers do **nothing but** peak readiness until 1 Oct: p95 latency, the December-Monday failure mode, load testing at 3× last year's peak minute. **Stop:** the September checkout cutover, and any new legacy feature work not on the peak-readiness list. Code freeze on the monolith 1 Oct. Renegotiate the vendor contract to price Delivery A separately, which converts their 7-month claim into a testable near-term commitment.

#### Reasoning

#### Classify the decision

**Decision type.** A *timing decision on an irreversible commitment, made under a one-sided information asymmetry.* Nobody disputes that the replatform happens; the question is when the cutover lands relative to a fixed, non-repeatable calendar window. The cutover itself is irreversible-in-practice (once merchandisers are authoring in the new content layer and orders flow through the new API, rollback costs days, not minutes). The asymmetry: the vendor's 7-month estimate is produced by the party paid for the 7-month plan, and is 36% below an estimate built bottom-up by the people who own the legacy code.

**Information regime.**
- *Known:* $180M revenue; 41% ($73.8M) in a 54-day window ≈ $1.37M/day; last year's 4-hour December degradation = $900k ⇒ ~$225k per peak-Monday hour; p95 3.1s; 9 engineers, 3 with checkout knowledge; $600k dual-run cost; 2-week release cadence.
- *Estimated:* 11 months (internal) vs 7 months (vendor). Both are estimates of the same unknown.
- *Unknowable at decision time:* defect severity of a new checkout under real peak load; trust/repeat-purchase damage from a second bad December; revenue uplift from the merchandiser's campaign.
- *Binding scarcity:* **option value against a fixed calendar.** Not money — $600k is 0.8% of peak revenue and 4.4 hours of peak-Monday outage. The scarce thing is the ability to be wrong cheaply between 1 Nov and 24 Dec.

#### Decision model

**Name:** *Peak-Window Blast-Radius Model.*

**Axes**
1. **Rollback latency under peak load** — time to return to a known-good order path once a defect appears on a December Monday.
2. **Peak-window exposure** — dollars at risk per hour of degraded checkout during 1 Nov–24 Dec, given the option's architecture at that date.
3. **Schedule buffer to freeze** — whole weeks between the option's projected ready date and a 1 October code freeze, and what estimate error the plan tolerates.
4. **Merchandiser capability at peak** — none / bolt-on templates / full content layer, by 1 November.

**Granularity.** Axis 1: three bins (minutes / hours / not-within-peak) — the resolution an on-call runbook actually distinguishes. Axis 2: dollars per *peak hour*, anchored to the observed $225k/hr, because that is the only calibrated incident data we own. Axis 3: whole weeks; quarter-week precision is theatre against a 4-month estimate spread. Axis 4: three ordinal bins, since campaign value is unquantified. Unit of analysis: **the peak hour**.

**Exclusions.**
- *Long-run TCO and engineering velocity beyond 18 months.* Excluded because it is near-identical across options 1 and 2 and shifts option 3 by only one year — an amount swamped by a single bad peak day. Including it would let a large, soft number drown a small, hard one.
- *Vendor contract terms, penalties, relationship.* NO DATA, and terms are renegotiable before signature; a model shouldn't be steered by a variable we control.
- *Team morale/retention.* NO DATA and not decisive at this magnitude.

#### Filled model

| | **Opt 1: Sept cutover** | **Opt 2: Jan cutover** | **Opt 3: Defer 1 yr** | **Opt 2′: Jan cutover + strangler content layer** |
|---|---|---|---|---|
| **Rollback latency at peak** | Not-within-peak (legacy decommissioned or unstaffed; 3 legacy experts redeployed) | Minutes — legacy is the live system, unchanged | Minutes | Minutes for checkout (legacy); page-level for content (edge route back to legacy templates) |
| **Peak exposure ($/peak hr)** | $225k/hr baseline × unquantified new-system defect multiplier. Novel checkout, zero prior December. Judgment conversion: worst case is not 4 hours but a multi-day partial | $225k/hr, known failure modes, mitigated by targeted latency/resilience work | $225k/hr, reduced by full-year hardening | Same as Opt 2 for checkout; content layer blast radius limited to non-checkout pages |
| **Schedule buffer to 1 Oct freeze** | **+2 weeks** on vendor estimate; **−15 weeks** on internal estimate. Plan tolerates ~6% estimate error; the two estimates differ by 57% | +14 weeks (Jan target, no peak dependency) | N/A | +14 weeks for checkout; content layer scoped to ~5 months, buffer ~8 weeks |
| **Merchandiser capability by 1 Nov** | Full content layer *if* the plan holds; none if it slips | None | Bolt-on templates (partial) | **Full content layer** on campaign/category pages |
| **Cost** | Vendor fee only | Vendor fee + $600k | Targeted-work cost, NO DATA | Vendor fee + partial dual-run (subset of $600k, exact figure NO DATA) |
| **Trust cost of second bad December** | NO DATA (case says "unknown") | NO DATA | NO DATA | NO DATA |

#### Derivation

The driving cells are **Rollback latency, Opt 1 = not-within-peak** and **Schedule buffer, Opt 1 = +2 weeks / −15 weeks**. A plan that tolerates 6% estimate error when your two estimates disagree by 57% is not a plan, it is a bet. Combined with a rollback cell that says "no way back during the window," Option 1 puts an unbounded fraction of $73.8M behind a single irreversible date. The $600k is 2.7 peak-Monday hours — it is the premium on an insurance policy, and the CEO's question answers itself once denominated that way.

Option 3 is rejected by the **Merchandiser capability** row and by paying a year of velocity for risk we can retire more cheaply. Option 2 is rejected only because it needlessly concedes the merchandiser's campaign — and the strangler variant (2′) recovers it: put the new front end and content layer in production **now** on non-checkout surfaces, where rollback is a routing change, and leave checkout on legacy through December.

**The cell that flips the verdict:** *Rollback latency at peak, Option 1.* If new checkout can run side-by-side with legacy and revert per-request in minutes, September stops being irreversible and becomes a reversible experiment — and the vendor plan becomes defensible despite the schedule gap.

#### Predictions

- 75%: vendor's full original scope is not in production, sign-off complete, by 30 September 2026.
- 80%: new front end serves ≥30% of non-checkout page views by 1 November 2026, with zero peak checkout incidents attributable to it.
- 65%: checkout p95 below 2.0s by 1 October 2026 from targeted work alone.

#### What would change my mind

If, by **15 April**, the team demonstrates per-request routing between new and legacy checkout with measured rollback under 5 minutes **and** the new checkout sustains 3× last peak's peak-minute order rate in load test, I was wrong about irreversibility, and I would switch to a September checkout cutover behind a traffic ramp (1% → 50%) with legacy kept hot and staffed through 24 December.


### Answer B

#### Recommendation

[NOT PROVIDED]

#### Reasoning

**1. Missing slip-tolerance / verifiability axis — stands; changes the model, sharpens the verdict.** Correct that Feb→Nov is an asymmetric wall and the matrix has no column for it. Correct too that this cuts *both* ways: A1/A3 dated "assumed pre-peak" are load-bearing and unverifiable in this structure. The right repair is not an error bar but a gate column: *can this be load-tested before peak, and by what date does it stop shipping.* Adopted as a new axis.

**2a. "High" reversibility on A1/A3 — stands; does not change the verdict.** Assigning reversibility by vehicle category with zero evidence about the work is exactly the sin the model avoids elsewhere; rescored to `NO DATA`, and for A3 replaced by verifiability, which is the property that actually matters. But Step 2's conclusion survives without it, because the real case against a September checkout cutover is slip asymmetry plus zero peak operating history, not reversibility. The phrasing was weak; the call was right.

**2b. $600k anchoring — stands; changes the CEO conversation, not the direction.** Every other cost is `NO DATA`, and Option 3 spends nine engineers for a year plus a still-unbuilt replatform. Do not present $600k as the price of going slower. Under the repaired model the full dual-carry mostly disappears anyway.

**3. Wrong compression of B1–B4 — stands, and is decisive.** This is the objection that matters. The model interrogated severability meticulously on the monolith side and then asserted "bundle" four times down the one column whose architecture is *defined* by decoupling. A headless stack is a content layer, a front end, and a commerce API — three deployables, and `/checkout` is routinely migrated last. Once unwelded, an option appears that the matrix could not represent and that serves the merchandising director in peak 2026, which neither Option 2 nor Option 3 does. The model never noticed it had made her ask unanswerable.

**4. Unstated big-bang assumption — stands; reinforces 3, does not rehabilitate September.** Dual-run is a technique, not a property of January. Granting a ramped cutover with fallback, the checkout path still should not move in Q4: a 7-month estimate against my own bottom-up 11 slips into the $73.8M window, and a ramp does not give you peak operating history. September dies on slip and history, not on reversibility.

**Where the critique overreaches:** it asserts route-level migration and content-layer-against-legacy as facts about *this* vendor's architecture, having just criticised the model for asserting the opposite. That is a spike, not a premise. And it ignores the staffing axis the model at least declared: nine engineers, three who know legacy checkout, cannot run a front-end migration *and* latency *and* resilience work. Scope must be cut, not just resequenced.

Outcome: repaired

The Capability Severability Matrix is the right instrument — it was applied inconsistently. Repairs: (i) split the headless vehicle into three (content layer, non-checkout front end, checkout front end); (ii) add **Slip tolerance to 1 Nov** and **Verifiable before peak?** columns; (iii) rescore A1/A3 reversibility to `NO DATA` and gate them; (iv) demote the $600k from anchor to line item; (v) drop A8/the bolt-on as the flip cell.

| Capability × Vehicle | Earliest date | Slip tolerance to 1 Nov | Verifiable pre-peak? | Q4 checkout exposure | Reversibility | Severable? |
|---|---|---|---|---|---|---|
| Latency × monolith patch (A1) | Assumed Q3 2026 | Thin; slip lands in window | **Yes — load test** | Yes, it touches checkout | `NO DATA` | Yes |
| Peak resilience × monolith patch (A3) | Assumed Q3 2026 | Thin | **Yes — load/game-day** | Yes | `NO DATA` (revert ≠ remedy) | Yes |
| Templating/merch autonomy × bolt-on (A6/A8) | `NO DATA` | `NO DATA` | `NO DATA` | None | Medium (migration debt) | Moot — dominated |
| **Merch autonomy × content layer on legacy rendering (this system)** | **Spike required; target Sep 2026** | Ramped, route-scoped | Yes (canary routes) | **None** | High (route-level fallback) | **Open — flip cell** |
| Non-checkout surfaces × headless front end (this system) | Sep 2026, % ramp | Route-scoped; slip = ship fewer routes | Yes | None | High | Yes |
| Checkout × headless front end (this system) | Vendor Sep / own Jan 2027 | **7-mo slip lands in window** | No peak history | **Total** | Low; rollback `NO DATA` | Yes — sever it, do it last |
| Cost | $600k full dual-carry (Jan variant); replatform total, targeted-work total, bolt-on total all `NO DATA` |

**Derivation:** this system is the only cell with total Q4 checkout exposure and no peak history — kill it for 2026 regardless of whose estimate is right. this system/this system carry no checkout exposure, so the September objection does not transfer to them. A1/A3 become gated, not scheduled. A6/A8 are dominated by this system: same capability, no migration debt.

**Before model choice: `unexpected`** — whether this was a replatform-timing question or three separable problems wearing one platform bet.

**After model choice: `unexpected`** — driven by discovering that severability had been tested on one side of the matrix only.

**Consequence:** the frame revision moved severability from the *capability* axis to the *vehicle* axis. The old frame could see only three dates on one binary, so it could not see that the merchandising director is servable in 2026 with zero checkout risk — inside it, every option failed her and no one said so. Optimising within it meant arguing Option 2 vs Option 3 over a $600k figure that is small and a set of costs that are `NO DATA`.

**What changed between the two:** the first classification suspected bundling; choosing a matrix and filling it made the bundling *visible as an unsupported assertion in four cells*, which prose could not have exposed.

---

**1. Recommendation.** Commission a two-week architecture spike (two senior engineers + vendor solution architect, **due 6 March**) answering one question: can the content layer publish into the *legacy* storefront's rendering, and can non-checkout routes be migrated behind a percentage ramp with instant fallback? If yes — the default — run three tracks: **(a)** content layer plus campaign/category/PDP routes live behind a ramp, feature-complete **15 Sept**, hard freeze **1 Oct**, merchandising director gets her peak-2026 campaign; **(b)** a three-person legacy crew on checkout latency and peak resilience, shipping **only** if a full-scale load test passes by **15 Sept** — the gate is go/no-go, not the calendar; **(c)** checkout cutover **January 2027**. Stop immediately: the bolt-on template editor, the September checkout cutover, and any planning that treats the replatform as one date. Tell the CEO: not $600k to go slower — declining to move checkout in Q4 while moving everything else now, at well under $600k because only checkout dual-runs.

- 75%: the spike confirms by 6 March that the content layer can serve non-checkout routes without moving checkout.
- 65%: merchandising publishes at least one campaign page through the new content layer to production traffic by 30 Sept 2026.
- 60%: had we taken the vendor's plan, checkout cutover would not have been production-complete by 15 Sept 2026 (assessable against vendor milestone slippage by then).

**3. What would change my mind.** If the spike shows checkout cannot be severed from the front-end migration — i.e. the vendor's architecture requires ≥80% of traffic to move atomically — or if by 6 March no route-level fallback to legacy rendering can be demonstrated in staging, I was wrong, and I would switch to: legacy through peak unchanged, build the bolt-on template editor now for the director's campaign, accept its migration debt, and cut over the full platform in January 2027.

#### Predictions

- 75%: the spike confirms by 6 March that the content layer can serve non-checkout routes without moving checkout.
- 65%: merchandising publishes at least one campaign page through the new content layer to production traffic by 30 Sept 2026.
- 60%: had we taken the vendor's plan, checkout cutover would not have been production-complete by 15 Sept 2026 (assessable against vendor milestone slippage by then).

**3. What would change my mind.** If the spike shows checkout cannot be severed from the front-end migration — i.e. the vendor's architecture requires ≥80% of traffic to move atomically — or if by 6 March no route-level fallback to legacy rendering can be demonstrated in staging, I was wrong, and I would switch to: legacy through peak unchanged, build the bolt-on template editor now for the director's campaign, accept its migration debt, and cut over the full platform in January 2027.

#### What would change my mind

[NOT PROVIDED]


### Answer C

#### Recommendation
Start the replatform now; cut over **12 January**, not September. L1–L3 (Feb–Mar) write the checkout parity spec and a shadow-traffic test harness, then work parity with the vendor Apr–Aug; **Sep–Oct they come off new build entirely** and own checkout latency plus the December failure mode; Nov 1–Dec 24 they are on-call only. G3–G4 ship a merchandiser template tool on the monolith by **1 October** for the campaign. Stop: cancel the September cutover date today, freeze all non-peak legacy feature work from 15 September, and stop routing vendor questions to L1–L3 ad hoc — one named liaison, capped hours. Tell the CEO the $600k buys the removal of six over-subscribed cells in September–December, not "going slower."

#### Reasoning
#### 1. The model, filled

**Conversions I made (stated, not smuggled):**
- The case names no engineers. The only staffing fact is "nine engineers, three know legacy checkout well." So rows are **L1–L3** (legacy-checkout-deep) and **G1–G6** (no differentiation given → identical rows; **NO DATA** on individual specialisation).
- "Peak season 1 Nov–24 Dec" → **Nov and Dec are peak on-call (PO)** months by majority claim. The 4-hour December outage is evidence that PO is a real, L-row-specific claim, not a rota formality.
- "Cut over in September with six weeks soak" → Sep = cutover, Oct = soak.
- My bottom-up 11 months from 12 Feb lands on **January** — that is the arithmetic behind Option B's cutover month, not an opinion about the vendor.
- Where two work types each claim >50% of a month, majority-claim cannot resolve it. I mark those **OVER**. That is the model doing its job.

**Grid A — vendor plan, September cutover**

| Row | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Jan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | KT | KT | NB | NB | NB | NB | NB | **OVER** (NB cutover + LC dual-run) | **OVER** (NB soak + LC + peak hardening) | PO | PO | NB |
| L2 | KT | KT | NB | NB | NB | NB | NB | **OVER** | **OVER** | PO | PO | NB |
| L3 | KT | KT | NB | NB | NB | NB | NB | **OVER** | **OVER** | PO | PO | NB |
| G1–G6 | NB | NB | NB | NB | NB | NB | NB | NB | NB | PO | PO | NB |
| Legacy release train / merchandiser tickets (owner) | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA | NO DATA |

**Grid B — start now, January cutover**

| Row | Feb | Mar | Apr–Aug | Sep | Oct | Nov | Dec | Jan |
|---|---|---|---|---|---|---|---|---|
| L1–L3 | KT | KT | NB (checkout parity w/ vendor) | LC (latency + Dec failure mode) | LC (peak hardening) | PO | PO | NB (cutover) |
| G1–G2 | NB | NB | NB | NB | NB | PO | PO | NB |
| G3–G4 | NB | NB | **NB → monolith template tool** | ship 1 Oct | NB | PO | PO | NB |
| G5–G6 | NB | NB | NB | NB | NB | PO | PO | NB |

**Grid C — defer one year:** L1–L3 = LC Feb–Oct, PO Nov–Dec, LC Jan. G1–G6 = LC/tooling all year. Zero OVER cells, zero NB cells.

#### 2. What the cells say

Grid A contains **six OVER cells** — L1, L2, L3 in September and October. Those are the same three people who are the only ones who can (a) certify checkout parity against eight years of legacy behaviour, (b) run the dual-write/cutover, and (c) be the ones you page when checkout degrades on the second Monday of December. September/October is also when peak hardening must happen. Three people cannot hold three majority claims. Grid A is not a schedule; it is an unresolved cell.

Grid B has **zero OVER cells**. The Sep/Oct L-row cells become LC (hardening the thing you are actually running through peak), and cutover moves to January, where nothing else claims the trio.

Grid B beats Grid C because the G-rows are full of NB in B and empty of it in C, at the same L-row cost.

**Merchandising, derived from the grid:** the monolith template tool occupies **no L-row cells**. G3–G4's Apr–Aug cells are free to take it. She can have editable templates before peak without touching the bottleneck.

**What the model cannot see:** it excludes the $600k duplication cost and excludes vendor-estimate credibility as an argument. So I am *not* claiming the vendor is wrong about seven months. Even if they are right, Grid A still has six OVER cells. The $600k is the price of resolving them; the model cannot tell you whether that price is worth it, and neither can I from inside it. It also cannot tell you whether the replatform is worth doing at all.

**L1–L3 × September (Grid A) = OVER.** If checkout cutover can genuinely be executed by vendor + G-rows with no material L1–L3 time — i.e. that cell is plain NB on the G-rows — Grid A's collision dissolves and September is achievable.

#### Predictions
- 80%: L1–L3 log ≥60% of their 1 Nov–24 Dec hours to on-call/incident work, verifiable from on-call and ticket logs.
- 70%: merchandiser-editable templates live on the monolith by 1 October with zero L1–L3 sprint assignments.
- 65%: new-platform checkout does not pass parity + load acceptance (p95 <1.5s at 2× last peak) before 1 December — vendor's seven-month estimate misses by ≥8 weeks.

#### What would change my mind
If by **15 May** the vendor has passed ≥95% of order flows in shadow-traffic parity testing while consuming **fewer than 40 cumulative hours** of L1–L3 time, I was wrong about the September cell, and I would switch to the September cutover with a hard 1 October go/no-go gate.


### Answer D

#### Recommendation
Cut over in January, not September. Buy the merchandiser her content layer before peak by decoupling it from the checkout replatform. Do the resilience work anyway, because it is required either way.

Sign the vendor to a January 20–27 cutover on a fixed-price contract with 25% holdback and deferred license start (VP Eng + CFO, contract signed by 6 March). Ship the headless content layer over the legacy storefront by 15 September, scoped to three named campaign capabilities from the merchandising director (scope locked 27 Feb). Assign the three legacy-checkout engineers exclusively to latency and peak resilience until 15 December, with p95 under 1.6s by 15 October and a 3× peak load test passed by 1 September. Freeze legacy storefront changes 1 November–5 January. Stop the September cutover plan and all non-checkout legacy feature work today.

#### Reasoning
**Why not September.** The vendor's seven months and your eleven are not two opinions about the same thing. Yours prices in the three engineers who know legacy checkout; theirs does not, and they carry none of the downside if peak breaks. Six weeks of soak in September tests September traffic, not the second Monday in December. Peak is $73.8M over 54 days. Last year's four-hour incident cost $900K — about $225K per hour on a peak Monday. The $600K duplication cost is therefore less than three hours of a bad peak Monday on an unproven stack. That is the whole CEO answer: we are not paying $600K to go slower, we are paying $600K for the option not to bet $73.8M on a vendor estimate that is 36% shorter than ours.

**Why not defer a year.** Latency, templates and resilience are worth doing, but doing them *instead* means paying twice: hardening a monolith you intend to retire, then replatforming in 2027 off an older codebase with the same three people. Do the targeted work as a hardening track inside the replatform year, not as a substitute for it.

**Why merchandising still wins.** Her constraint is templates, not checkout. Ship the content layer first, in front of the legacy monolith at the edge — home, category, and campaign/landing pages served from the new content system, with PDP, cart and checkout untouched on legacy. Same CMS and same rendering layer used after January cutover, so it is not throwaway. She names the three campaign capabilities she cannot express today by 27 February; we scope to exactly those and nothing else.

**Schedule and people.**
- 12 Feb–15 Dec: the three legacy-checkout engineers own hardening only. Targets: checkout p95 under 1.6s by 15 Oct; load test at 3× last year's peak-Monday rate by 1 Sept; circuit breakers and a static degraded-checkout path so the December failure mode caps at minutes, not hours.
- Six engineers plus vendor: content layer live 15 Sept, freeze 1 Oct. Then full replatform build.
- 1 Nov–5 Jan: total change freeze on legacy storefront except sev-1.
- Cutover 20–27 Jan, after the returns wave. The three checkout engineers join the replatform 15 Dec.

**Contract.** Renegotiate before signing: fixed price, 25% holdback released on January cutover acceptance, new-platform license start deferred to 1 Nov, vendor-side penalty for missing the January date. That should take $150–250K off the $600K. Bring the vendor's delivery lead into the same room as your three checkout engineers for a two-day scope walkthrough of the legacy checkout by 6 March, and reforecast jointly. If the vendor will not re-baseline after seeing the code, that is disqualifying information about the seven-month number.

**Stop doing:** the September cutover plan; all non-checkout legacy feature work; the two-week release train for storefront content once the content layer ships (merchandisers publish continuously).

#### Predictions
- 80%: by 30 June the replatform program is ≥4 weeks behind the vendor's original seven-month baseline on their own burndown.
- 70%: checkout p95 is below 1.6s in production by 15 October.
- 65%: no checkout degradation exceeding 30 continuous minutes between 1 November and 24 December.

#### What would change my mind
If by 15 May the vendor has the new checkout running in production on ≥10% of live traffic at p95 under 1.5s and error rate under 0.1%, *and* my three legacy engineers independently scope the remaining work at under three months, I was wrong about the estimate gap and I would switch to a 1 September cutover with a hard rollback-to-legacy gate on 1 October. Conversely, if the edge content layer cannot render category pages under 800ms at peak load in a 15 April prototype, I would cancel the pre-peak content layer and give merchandising three engineer-built campaign templates instead.


### Answer E

#### Recommendation
Start now, sequenced by risk-bearing component. G1–G6 plus the vendor build the content layer and non-checkout front end against the legacy commerce API; live on ≥80 percent of PLP/PDP traffic by **31 August**, hard freeze **1 October**. Checkout stays on legacy through **24 December** — no cutover, no exceptions. L1 and L2 run latency and resilience on legacy checkout **Feb–Oct**, starting with a written root-cause post-mortem of last December's four hours, due **6 March**. L3 owns the checkout API contract at ~30 percent. L1–L3 hold peak on-call on the system they know. Checkout cuts over **Feb–Mar Y2**, not January — the eleven-month bottom-up estimate needs the slack. **Stop:** the bolt-on template tool (the real content layer supersedes it), all legacy feature work off the latency/resilience path, and any vendor conversation premised on a September full cutover. Contract the vendor to this sequence and hold payment milestones to the August date.

#### Reasoning
no component axis. Stands. Changes the verdict. The case names three separable pieces (front end, commerce API/checkout, content layer). Only the checkout path carries peak risk and only it needs L1–L3; only the content layer is what merchandising needs. Collapsing them into one `NB` token made the dominating option unrepresentable. This is a category error, not a scoring error.

"27 vs 9 vs 0" is a numerator with no denominator. Stands. Changes the verdict. The model itself declared demand NO DATA and then ranked supply. The freeze-month asymmetry and assumption 7 (legacy hardening unfunded under A — backwards, since legacy is A's rollback target) are real manufacturing. C's sole stated advantage over B dissolves.

`PO` as exclusive full-month occupancy. Stands. Does *not* change the verdict. Four hours across a 54-day window is a duty cycle, not full occupancy, and the flip cell was inflated. But relaxing it only makes A *schedulable*, not *wise*: A still puts a six-week-old checkout in front of $73.8M with the three people who understand the fallback split across two stacks. Correct objection, no verdict movement — and under my model L1–L3 are deliberately kept on legacy checkout in Nov–Dec anyway, so the occupancy fraction stops being load-bearing.

twelve-column horizon hides C's year-two cutover. Stands. Changes the verdict. January + 11 months = December Y2, inside the next peak. C reproduces the collision off-grid. The frame scored A and B with their worst month and C without. It also foreclosed the obvious repair: cut over Feb–Mar Y2, not January.

The Three-Engineer Bottleneck Schedule is a supply model with one work-type token for the entire replatform. Its binding insight (L1–L3 are the constraint) survives and I keep it as a row in the new model. But an instrument that cannot express component-wise sequencing cannot decide a case whose answer *is* component-wise sequencing. Repairing it would mean adding the missing axis, restating demand, and extending the horizon — at which point it is a different model. I replaced it.

Component × Peak-Risk × Bottleneck-Dependency

| Component | Cuts over | In peak window? | Needs L1–L3? | Merch value | Evidence for peak risk |
|---|---|---|---|---|---|
| Content layer (merch-editable) | mid-Aug Y1 | No — frozen 1 Oct | No | **The campaign** | Read/render tier; no order path |
| Front end: home/PLP/PDP | mid-Aug Y1 | No — frozen 1 Oct | No (G-rows + vendor) | High | Degradation = slow browse, not lost orders |
| **Checkout + payments + order pipeline** | **Feb–Mar Y2** | **No** | **Yes, all three** | None | **The 4-hour Dec outage lived here** |
| Legacy checkout hardening (latency, resilience) | continuous | Yes, as the live system | Yes (L1+L2, Feb–Oct) | None | 3.1s p95; $900k loss |
| Integrations (ERP/OMS/payments) | with checkout, Y2 | No | Partial | None | NO DATA |
| Duplication cost of this split | rendering/content tier only | — | — | — | NO DATA (finance's $600k prices *both* systems, not this) |
| Engineer-months required to fix the Dec failure mode | — | — | — | — | **NO DATA — root cause unstated** |
| Vendor headcount/skills | — | — | — | — | NO DATA |

Bottleneck row, L1–L3: Feb–Oct = legacy latency + resilience (L3 also owns the checkout API contract, ~30%); Nov–Dec = peak on-call on a platform they have known for years, zero cutover; Jan–Mar Y2 = checkout port.

Peak risk is not distributed evenly across the replatform; it is concentrated almost entirely in one component. Ship the two low-risk components before the window and the merchandising director gets her campaign *during* the 41 percent, not after it. Hold the high-risk component behind the window and L1–L3 spend the year hardening the exact system they will be paged about. The CEO's "$600k to go slower" collapses: you are not going slower, and you are not duplicating both platforms — only the rendering tier.

**Flip cell:** *Checkout is separable — a new front end can transact against the legacy checkout/commerce API without rewriting checkout.* If false, there is no partial cutover, and I fall back to full replatform with a Feb–Mar Y2 cutover. Test this in two weeks with a vendor-led spike, not a slide.

#### Predictions
- `70%: content layer and non-checkout front end serving ≥80% of PLP/PDP traffic in production by 31 August, with merchandisers publishing template changes without an engineering release.`
- `65%: no checkout degradation exceeding 30 minutes between 1 November and 24 December; legacy checkout p95 ≤ 2.4s measured under load by 1 October.`
- `75%: the 6 March post-mortem attributes December's four hours to a bounded defect (pool exhaustion, N+1, provider timeout, cache stampede) rather than an architectural p95 floor.`

#### What would change my mind
If the vendor spike shows the front end cannot transact against legacy checkout — or if legacy checkout p95 is still above 2.6s after 12 engineer-weeks of tuning by **30 June** — I was wrong about separability or about the monolith's ceiling, and I switch to a single full replatform with cutover in **February–March Y2**, buying peak-Y1 insurance instead (queueing, static fallback, capacity headroom) rather than continuing to fund latency work that cannot land.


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
