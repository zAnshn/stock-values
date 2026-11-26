# Human evaluation — case M06 (tier M)

Case 4 of 6. About 90 seconds.

---

## The decision case

You are the founder and CEO of Kettleworth, which makes a 299 dollar countertop coffee grinder sold directly through your own site. You are 34 people. Last year you sold 42,000 units at a 58 percent gross margin. Blended customer acquisition cost is 61 dollars and has crept up from 44 dollars over two years. You hold about 5.5 million dollars in cash and have never raised institutional capital.

A national housewares retail chain with 1,100 stores has made you an offer. Terms as written:

Volume: they will commit to 120,000 units over eighteen months, with quarterly purchase orders.

Price: 146 dollars per unit wholesale. After a 4 percent co-op marketing contribution, a 3 percent damage and defect allowance, and their required end-cap placement fee, your contribution works out to roughly 19 percent gross margin per unit.

Terms: net 60 payment. You must carry inventory to support their replenishment model, which their category buyer estimates at about 1.1 million dollars of additional working capital, financed by you. Unsold units may be returned for full credit at the end of each season, at your freight cost.

Exclusivity: none, but the contract prohibits you from selling below their shelf price on your own site, including promotions, for the duration.

Your head of growth is enthusiastic: the retailer's stores would put the grinder in front of far more people than your ad budget can reach, and 120,000 units is nearly three times your current annual volume. Your operations lead is worried about the working capital and has never managed a retail replenishment cycle. Your contract manufacturer needs a 90-day commitment and a deposit to hold capacity.

Accept, negotiate, or decline?

---

## The answers

### Answer A

#### Recommendation

**Stands on the arithmetic, does not change the verdict, and is half-wrong about the consequence.** a reviewer is right that A1 (DTC burn, NO DATA) alone swings W25 by ~±$0.9M and that a $2.0M point-estimate floor is not a test. But note the direction: *every* named uncertainty (CM pre-pay, COGS at $118, end-cap lump, deposit size, deductions) pushes the trough **down**. A distribution that is one-sided against you is not a reason to withhold a verdict — it is the verdict. The correct repair is not "we can't know," it is to re-set the floor on the pessimistic tail. **Adopted as a repair to the floor test; rejected as a challenge to "decline."**

#### Reasoning

**Obj 1 — no axis for amount/existence uncertainty on the receivable (quarterly POs + full-credit returns = the chain committed to nothing).**
**Stands. Changes the model, not the verdict.** This is the strongest objection. A quarterly PO against a full-credit return right is consignment with the float assigned to us. The right object is *exposure at the moment PO3 is not issued*, and the ledger has no cell for it. But the original verdict was already "decline as written," and this deepens it. What it genuinely changes is negotiation order: the first counter-clause is a non-cancellable minimum take or true consignment, not net-15. **Adopted.**

**Stands on the arithmetic, does not change the verdict, and is half-wrong about the consequence.** a reviewer is right that A1 (DTC burn, NO DATA) alone swings W25 by ~±$0.9M and that a $2.0M point-estimate floor is not a test. But note the direction: *every* named uncertainty (CM pre-pay, COGS at $118, end-cap lump, deposit size, deductions) pushes the trough **down**. A distribution that is one-sided against you is not a reason to withhold a verdict — it is the verdict. The correct repair is not "we can't know," it is to re-set the floor on the pessimistic tail. **Adopted as a repair to the floor test; rejected as a challenge to "decline."**

**Stands, and it is the cheapest to fix.** The model's entire thesis is that percentages hide lumpy timing; it then smoothed the one item that is almost certainly lumpy and front-loaded. $165k–$550k landing in W0–13 kills the model's own friendly case. **Adopted as an explicit Week-0 row, sized NO DATA.** Verdict unchanged (deepened). The internal inconsistency a reviewer spots in passing — §1 shows two returns events, §2's total implies five — is real; §1 is wrong, §2's total is right. Corrected.

**Stands, and it is the one that kills §3.** The flip cell was a timing instrument aimed at a problem that is partly an amount problem. Chargebacks net against the next remittance; factoring does not escape them. With an ops lead who has never run replenishment and a separately-carved 3% defect allowance, 3–8% first-year deductions is the base case, not the tail. **Adopted: the flip cell is demoted.**

Outcome: repaired

The verdict survives every objection — all four push the same direction. What does not survive is §3, the single-cell flip claim, which is the part a CEO would act on Monday. I kept the weekly cash-trough ledger (it correctly found that 22 consecutive $0 receivable cells precede $4.9M of locked outflow) and made four changes: added an **amount/existence-certainty flag** alongside the timing flag; added a **cancellation-exposure row**; broke out the **end-cap fee as a Week-0 line**; and **replaced the single flip cell with a two-cell conjunction**.

| Cell | Value | Certainty |
|---|---|---|
| Opening cash | $5.5M | Firm |
| DTC incremental burn (A1) | NO DATA | Swings trough ±$0.9M at $50k/mo |
| CM quoted unit cost at 30k builds | NO DATA (model back-solves $103.50; DTC-implied is $125.58) | **Unverified — see flip cell** |
| CM deposit | NO DATA (modelled $776k) | Locked at W0 |
| End-cap fee, dollars + date | **NO DATA** (1,100 stores × $150–500 ⇒ $165k–$550k, W0–13) | Locked, front-loaded, unsized |
| Locked outflow W0–W21 | ~$4.9M + end-cap | **[L]** |
| Receivable cells W0–W21 | **$0.00 × 22 weeks** | — |
| First receipt | $2,556k gross, net 60 → W22–25 | Timing uncertain **and amount uncertain: −3–8% deductions = −$77k to −$204k** |
| W25 trough (point) | $0.0M | Distribution ~$3M wide, **one-sided downward** |
| **Exposure at PO3 non-issuance (new)** | Builds 1–2 committed ~$5.4M; one receipt ~$2.4M net; **~$3.0M cash gone, ~$1.4M of it as pipeline + returned inventory, DTC price-frozen 6 months** | **[L]** — this is the real bet |
| Retailer's downside if it walks | **$0** | Firm |
| In-horizon net cash change | −$4.0M or worse | — |
| Cash margin per unit | $24.28 → **~$17–19 after deductions** | — |
| Revised floor test | W25 ≥ **$3.5M** on pessimistic-tail inputs (was $2.0M point estimate) | — |
| Repaired flip cell | **Conjunction, below** | — |

**Decline as written — this week — and issue a single counter, not a negotiation posture.** You (CEO) call the category buyer by **Friday 28 Aug 2026** and say the deal is not financeable in its current shape. Send one term sheet with four clauses, all required, no à-la-carte:

1. **Non-cancellable minimum take of 40,000 units over two quarters**, or title transferring to the chain at DC receipt (true consignment). Absent this there is no receivable to discuss.
2. **Returns capped at 5% of sell-in, retailer pays return freight.**
3. **Deposit or net-30 on PO1; compliance chargebacks capped at 2% of invoice**, disputes resolved before netting.
4. **Price-parity narrowed to non-promotional list price.**

Before that call, ops lead gets **two numbers by Wed 26 Aug**: the CM's actual quoted per-unit price at 30k builds, and the end-cap fee as dollars with a payment date. If the CM quote lands near $125, cash margin is ~$2/unit and you decline outright regardless of terms.

**Stop immediately:** the CM 90-day capacity commitment and deposit — do not pay it, do not sign it. That single [L] cell at Week 0 is what removes your option to walk, and you currently have no verified unit cost to justify it. Stop treating "faster payment" as the thing to win.

**Flip cell:** the **CM's actual quoted unit cost at 30k volume**. If it comes back at ~$103, the deal is a financing problem and clauses 1–3 can solve it. If it comes back above ~$118, no term sheet saves it and the answer is decline, full stop.

- **75%:** the chain refuses clause 1 (non-cancellable minimum take) outright by **30 Sep 2026**, offering payment-timing concessions instead.
- **60%:** the end-cap fee, when quoted in dollars with a date, exceeds **$250k payable inside the first 90 days**.
- **55%:** the CM's quoted per-unit price at 30k builds comes in **above $110**, i.e. above the model's back-solved $103.50.

If the CM quotes **below $100/unit at 30k builds** by 26 Aug **and** the chain concedes a non-cancellable 40,000-unit minimum with a 5% returns cap by 30 Sep, I was wrong to treat this as unfinanceable, and I would switch to **accept the phased 40,000-unit version financed by a $2M receivables-backed facility** — not the full 120,000.

#### Predictions

- **75%:** the chain refuses clause 1 (non-cancellable minimum take) outright by **30 Sep 2026**, offering payment-timing concessions instead.
- **60%:** the end-cap fee, when quoted in dollars with a date, exceeds **$250k payable inside the first 90 days**.
- **55%:** the CM's quoted per-unit price at 30k builds comes in **above $110**, i.e. above the model's back-solved $103.50.

#### What would change my mind

If the CM quotes **below $100/unit at 30k builds** by 26 Aug **and** the chain concedes a non-cancellable 40,000-unit minimum with a 5% returns cap by 30 Sep, I was wrong to treat this as unfinanceable, and I would switch to **accept the phased 40,000-unit version financed by a $2M receivables-backed facility** — not the full 120,000.


### Answer B

#### Recommendation

Do not accept. Do not pay the CM deposit — tell the contract manufacturer this week that you are holding, and stop the 90-day clock rather than buying an option you may not exercise. You (CEO) send a written counter to the category buyer by **September 4, 2026** containing the five terms above, with the shelf-price floor and 5% returns cap marked explicitly as conditions of signature, not opening positions. Have your Ops lead build a per-store-per-week sell-through model for the pilot in parallel by September 18 so you can evaluate their counter on evidence. Stop treating this as a volume decision — the head of growth's "three times our volume" framing is the thing to kill, because unsold returned units are not volume. If no acceptable counter by **October 31, 2026**, decline in writing and redirect the quarter's attention to the CAC problem, which is the actual business issue.

#### Reasoning

Deal contribution: 120,000 × ($146 × 19%) ≈ **$3.3M gross profit over 18 months** (~$2.2M/yr). Verify that 19% first — at your DTC COGS of $125.58 (58% of $299), $146 wholesale is 14%, not 19%. Someone is assuming volume-driven COGS reduction that the CM has not quoted.

Against that, three structural problems:

**1. The pricing clause hands a third party control of your DTC P&L.** It binds your floor to *their* shelf price with no floor on what they can set it to. Housewares chains at $146 cost routinely shelf at $199 as a traffic driver. At $199 your DTC gross margin falls from 58% to 37% — roughly **$4.2M of annual gross profit destroyed on your existing 42,000 units to buy $2.2M**. You do not need a forecast to know that trade is bad; you need a number in the contract.

**2. It is not a 120,000-unit commitment.** Full-credit seasonal returns at your freight cost make it consignment with extra steps. The retailer carries zero demand risk and therefore has zero incentive to sell through. At 60% sell-through you eat ~$6M of COGS and issue ~$7M of credits — against $5.5M of cash and no institutional backer. This structure can kill the company outright, and that outcome is not remote.

**3. You are financing the whole thing.** $1.1M working capital + CM deposit + net 60 + return freight, from a team that has never run a replenishment cycle.

Retail may well be the right channel — your real problem is CAC creeping 44→61, and shelf space is a genuine answer to that. These terms are not.

Two terms are disqualifying, not negotiable:

- **Minimum shelf price of $279** written into the contract (or delete the pricing clause entirely).
- **Returns capped at 5% of units shipped per season**, defect allowance separate.

Three that are negotiable: wholesale to **$168** with total allowances capped at 4%; **net 30**, or net 60 with them funding the CM deposit; and — the substantive ask — replace the 120,000-unit commitment with a **250-store, 15,000-unit, one-season pilot** with non-cancellable POs and a 25% deposit. The pilot gives you a real sell-through rate per store per week, lets Ops learn replenishment at $150K of exposure instead of $1.1M, and defers the CM capacity decision by a full quarter.

If they will not put a shelf-price floor in writing, decline and say so plainly. A buyer who won't commit to a floor intends to use you as a price weapon.

#### Predictions

- `70%: The retailer refuses a contractual minimum shelf price at or above $279, and no full-volume agreement is signed on the original terms, by October 31, 2026.`
- `55%: The retailer accepts some form of reduced-scope pilot (≤25,000 units, one season) by November 30, 2026.`
- `85%: Kettleworth's DTC gross margin remains at or above 55% through FY2027, because no price-parity clause was signed.`

#### What would change my mind

If the retailer returns a written counter that includes **both** a minimum shelf price of $279 or higher **and** seasonal returns capped at 5% of units shipped or lower, by October 31, 2026, then I was wrong to insist on a pilot — the downside cases that drive my objection are closed — and I would sign the full 120,000 units at $146 without waiting for pilot data, financing the $1.1M from cash. Conversely, if pilot sell-through comes in **below 1.2 units per store per week** over a full season, I was wrong that retail solves the CAC problem, and I would decline the scale-up and put the capital into fixing DTC acquisition instead.


### Answer C

#### Recommendation
Decline as written; counter within 14 days (by 4 September 2026). I write and own the counter personally. Four must-haves, all breaking: (a) strike the price-parity clause entirely, or cap it at everyday advertised price with four promotional windows per year plus bundles carved out; (b) replace full-credit season returns with a fixed markdown allowance capped at 6% of units shipped, freight split; (c) pilot first — 350–400 doors, 30,000 units over two quarters, **non-cancellable POs**; (d) net 30, or net 60 with retailer-funded initial stocking order. Ops lead + CM: obtain a binding landed-cost quote at 80k/yr by 30 September. **Do not pay the CM deposit and do not book capacity until the quote and the parity clause are both resolved.** Stop now: the head of growth's 1,100-door planning work; redirect that headcount to the CAC problem (44→61), which is the actual business issue and which this deal does not solve.

#### Reasoning
**Decision type: an irreversible resource commitment wearing the costume of a reversible experiment — plus a negotiation under information asymmetry.** The asymmetry of reversal is the whole case. My side is irreversible: a 90-day CM capacity commitment plus deposit, $1.1M of inventory, an 18-month price-parity covenant on my own site. Their side is fully reversible: "unsold units may be returned for full credit." A 120,000-unit "commitment" that can be unwound by returning goods is not a commitment, it is a consignment with my freight bill attached. They also know per-door sell-through for this category and I do not.

**Information regime.**
- *Known:* my DTC economics ($299, 58% GM = $173.42 gross/unit, $61 CAC → $112.42 contribution/unit), 42,000 units, $5.5M cash, 34 people, no institutional capital, no credit line mentioned.
- *Estimated (by someone else, not me):* the 19% contribution figure, which back-solves to a landed COGS near $105 — a ~16% reduction from my current $125.58 — that no one has quoted. The $1.1M working capital is *their category buyer's* estimate.
- *Unknowable now:* sell-through per door per week, season-one return rate, halo effect on DTC, whether they keep the doors in year two.
- *Binding scarcity:* **option value** on the DTC pricing lever, then cash. Not information — I could buy the information cheaply with a pilot, which tells you the deal shape is wrong, not the data.

**Name: Asymmetric Commitment Ledger.** Score each contract clause separately, because in a negotiation the clause — not the deal — is the tradeable object.

**Axes**
1. **Reversal bearer** — who absorbs the loss if this clause is exercised or fails. Three positions: Kettleworth-only / Shared / Retailer-only.
2. **Cash-at-risk** — Kettleworth dollars locked before the corresponding cash comes back in.
3. **Deal contribution** — dollars per unit or per period generated by this clause.
4. **DTC engine effect** — impact on the $12.5M, 58%-margin business: Accretive / Neutral / Dilutive.

**Granularity.** Axes 1 and 4 are 3-point ordinals; axes 2 and 3 are dollars. Unit of analysis = one contract clause. Three points, because the only downstream action is sorting clauses into keep / fix / walk — a five-point scale would be false precision when the end-cap fee is undisclosed and sell-through is unknown.

**Exclusions.**
- *Brand halo / awareness value.* Excluded because it is unmeasurable before signing and is precisely the argument that will be used to justify every bad term. If it is real, the retailer can pay for it in cash terms.
- *Competitive shelf-space defence.* Excluded: I am DTC-native, hold no shelf to defend, and the case names no rival racing for the slot.
- *Post-contract COGS learning curve.* Excluded: the CM has offered a capacity deposit, not a volume price.

| Clause | Reversal bearer | Cash-at-risk | Deal contribution | DTC effect |
|---|---|---|---|---|
| 120k units / 18mo, quarterly POs | **Retailer-only** (returns clause voids it) | Production commitment (NO DATA on deposit $) | $27.74/unit × 120k ≈ $3.33M over 18mo ≈ $2.22M/yr | Neutral |
| $146 wholesale → 19% | Kettleworth-only | — | $27.74/unit *est.*; implies landed COGS ≈$105 vs $125.58 today — **unquoted** | Neutral |
| 4% co-op + 3% defect + end-cap | Kettleworth-only | ~$10.22/unit for co-op+defect; end-cap = **NO DATA** | Negative | Neutral |
| Net 60 | Kettleworth-only | ~$1.95M peak receivable float (20k-unit quarterly PO × $146, 60-day carry) | — | Neutral |
| $1.1M replenishment inventory | Kettleworth-only | $1.1M | — | Neutral |
| Season returns, full credit, my freight | **Retailer-only** | Unbounded within volume: production + return freight + refurb (NO DATA on refurb cost) | Converts revenue to zero retroactively | Neutral |
| **Price parity incl. promotions, 18mo** | Kettleworth-only | $0 | $0 | **Dilutive** |
| CM 90-day commitment + deposit | Kettleworth-only | NO DATA | — | Neutral |
| **Totals** | 6 of 8 clauses Kettleworth-only | **≥$3.05M of $5.5M cash (55%+)** | **~$2.22M/yr** | 1 dilutive, 0 accretive |

*Qualitative conversion:* the parity clause is scored Dilutive because with CAC up 44→61, promotional pricing is my main remaining defence, and this clause removes it for 18 months across the entire 58%-margin book to protect a 19%-margin one.

Three cells drive it. **Reversal bearer: 6 of 8 clauses Kettleworth-only, and the two Retailer-only cells are exactly the two that make the volume real.** **Cash-at-risk ≥$3.05M of $5.5M** with no institutional backer and no facility. **DTC effect: one Dilutive, zero Accretive** — the deal takes value out of the good business to feed the bad one. A deal that mortgages a $112.42-contribution unit to sell a $27.74 unit is a downgrade wearing a volume number.

**The single cell that flips this:** *Deal contribution — $27.74/unit, resting on an unquoted COGS of ~$105.* If the CM's binding quote at 80k/yr lands above ~$118 landed, contribution collapses toward zero and no clause redraft rescues it — decline outright, no counter. If it lands at or below $100, the deal is materially better than modelled and the parity clause becomes the only fight.

#### Predictions
- `70%: the retailer refuses to strike price parity outright but accepts a limited promotional carve-out, by 20 October 2026.`
- `60%: the CM's binding quote at 80,000 units/yr comes in above $105 landed, i.e. the 19% figure proves optimistic, by 30 September 2026.`
- `65%: the retailer rejects or counters the ≤400-door non-cancellable pilot with a door count above 700, by 30 November 2026.`

#### What would change my mind
If the CM's binding 80k/yr quote lands at or below $100 landed **and** the retailer accepts non-cancellable POs on a pilot of ≤400 doors, by 31 October 2026, I was wrong to treat this as a value-destroying deal, and I would sign the pilot immediately — while still walking if parity survives in full. Conversely, if the quote exceeds $118 landed by 30 September 2026, I abandon the counter-offer entirely and decline without further negotiation.


### Answer D

#### Recommendation
Negotiate, with a single non-negotiable counter, and do not spend a dollar until it lands. You (CEO) send one counter within 14 days — by **4 September 2026** — containing four terms as a package: (a) returns capped at 5% of units shipped, netted against the next invoice, not full credit; (b) net 30, not net 60; (c) retailer-funded or PO-financed replenishment inventory, or a firm non-cancellable take on the pipeline; (d) price-floor clause struck, or limited to units matching their SKU. Volume reduced to a 40,000-unit first tranche with a reorder option at your election. In parallel, your ops lead gets the CM's payment terms in writing by **28 August** — that single fact governs the trough. **Stop now:** do not pay the CM deposit, do not sign the 90-day capacity commitment, and pause any hiring predicated on retail volume. If the counter is refused on (a) or (c), decline in writing and walk.

#### Reasoning
Unit economics used in the ledger (derived from case facts)

| Item | Value | Source |
|---|---|---|
| DTC contribution/unit | $299 × 58% − $61 CAC = **$112.42** | case |
| DTC weekly contribution (pre-opex) | 808 units/wk × $112.42 = **~$90.8k/wk** | derived |
| Retail contribution/unit | $146 × 19% = **$27.74** | case |
| Retail COGS/unit implied | $146 − $27.74 = **$118.26** | derived — note: DTC COGS implies $125.58; the $7.32 gap is unexplained. **NO DATA** |
| Cash cost of one 20k-unit PO | 20,000 × $118.26 = **~$2.37M** | derived |
| CM deposit amount | **NO DATA** |
| CM payment terms | **NO DATA** — ledger assumes cash-on-shipment (see flip cell) |
| Opex for 34 people | **NO DATA** |
| Retailer shelf price (sets DTC price floor) | **NO DATA** |
| % of DTC volume that is promotion-driven | **NO DATA** |

Qualitative conversions: "ops lead has never managed retail replenishment" → converted to a **+15% overage on the $1.1M buffer** is *not* done (no factual basis); instead recorded as **execution risk, unquantified, excluded by model**. "Unsold units returnable for full credit" → converted from a contract clause to a **ledger flag: all retail receipts marked REVOCABLE, not timing-certain**.

Weekly Cash Trough Ledger (78 weeks, $100k bands)

| Weeks | Cash committed & irrevocable (cum.) | Cash receivable & timing-certain | Cash depth (band) |
|---|---|---|---|
| 0–3 | CM deposit (NO DATA) + 90-day capacity lock — **LOCKED** | DTC only, ~$90.8k/wk — **CERTAIN** | $5.5M–$5.8M |
| 4–13 | Q1 build $2.37M — **LOCKED** on wk-0 capacity commit | DTC only | $4.4M–$5.0M |
| 13 | + $1.1M replenishment pipeline — **LOCKED** | Retail invoice raised, $0 cash | $3.3M–$3.9M |
| 14–20 | Q2 build begins, ~$1.2M by wk 20 — **LOCKED** (quarterly PO cadence forces overlap) | DTC only; retail = **REVOCABLE** | $2.2M–$2.9M |
| **21–22** | **Cum. retail cash out ≈ $4.67M + deposit** | First retail receipt ≈ $2.65M (net of 4% co-op, 3% allowance, end-cap fee) — **REVOCABLE, subject to full-credit seasonal return** | **$1.9M–$2.7M ← DEEPEST TROUGH** |
| 23–34 | Q2 build completes + Q3 build; ~$2.37M/quarter rolling — **LOCKED** | Retail receipts lag 60d behind each delivery; season-end return credit unquantified — **NO DATA** | $1.8M–$2.8M, flat |
| 35–52 | Rolling $2.37M/quarter | Rolling ~$2.65M/quarter, **less returns freight (NO DATA)** | $1.8M–$3.0M |
| 53–78 | Final POs; end-of-season return exposure peaks | Cumulative retail contribution across 120k units = **$3.33M total** | $2.0M–$3.5M |
| Contra-entry, weeks 0–78 | **DTC price-floor clause** — removes promotional pricing from the channel generating $90.8k/wk | Magnitude **NO DATA** | Unquantifiable erosion of the only CERTAIN column |

What the ledger says

Three cells decide it.

**Week 21–22, "Cash depth."** The trough sits at $1.9M–$2.7M against a business whose rolling quarterly retail build alone costs $2.37M. At the trough, one quarter's production obligation exceeds or matches remaining cash. There is no institutional capital line to bridge it.

**Week 21–22, "Receivable" column, flag REVOCABLE.** The full-credit seasonal return right means no cell in the receivable column is timing-certain. The model's entire right-hand axis is structurally empty for this deal. That is disqualifying on the model's own terms — it is a ledger where all outflows are locked and no inflow is.

**Weeks 53–78, total retail contribution $3.33M.** Eighteen months of a $4.67M+ trough buys $3.33M of gross profit — and that is gross, before the ops hire, the freight on returns, and the working-capital carry. The deal does not pay for its own trough.

**The contra-entry.** The price-floor clause degrades the DTC column, which is the only source of certain cash in the ledger. Magnitude is NO DATA, so the ledger cannot size it — but it is directionally negative on the certain column and positive on the revocable one.

**What the model cannot see, stated rather than smuggled:** whether 1,100 stores of shelf presence is worth $3.33M of foregone certainty. This model treats retail-sourced LTV and brand reach as noise. Your head of growth's argument is real and this ledger is deaf to it. If you believe distribution is existential, this is the wrong ledger — but nothing in the case says it is.

**Flip cell:** *Weeks 4–13, "Cash committed and irrevocable — Q1 build $2.37M, cash-on-shipment."* CM payment terms are NO DATA. If the CM will take net-90, or payment on retailer remittance, the trough shallows to roughly $3.5M–$4.2M and the deal becomes financeable. Everything above rests on that assumption.

#### Predictions
- 75%: the retailer refuses to strike the full-credit return clause outright, offering at best a returns cap above 10%, by 15 October 2026.
- 60%: the CM requires cash on or before shipment rather than net-90, confirmed in writing by 28 August 2026.
- 70%: no signed contract on the original 120,000-unit / net-60 / full-return terms by 31 December 2026.

#### What would change my mind
If the CM confirms in writing by 28 August 2026 that it will accept payment at net-90 or on retailer remittance, **and** the retailer caps returns at or below 5% netted against invoice, the modelled week-21 trough stays above $3.5M — I was wrong, and I would switch to accepting a 40,000-unit first tranche immediately, with the reorder option retained. Conversely, if promotion-driven orders exceed 25% of DTC units in the trailing twelve months, the price-floor contra-entry alone kills the deal at any terms, and I would decline outright rather than negotiate.


### Answer E

#### Recommendation

Column C. **CEO takes one term list to the category buyer by 5 September 2026:** (1) distinct retail SKU — different model number and colorway — shelf $249, parity clause scoped to that SKU only; (2) firm non-cancellable quarterly POs, or seasonal returns capped at 10% of units shipped with retailer paying freight; (3) carve out subscription, accessories, refurbished, owned-list. **Stop demanding a $299 shelf floor** — it was the most expensive term available. **Ops lead + finance:** verify the 19%/58% cost inconsistency and model $1.1M inventory on net-60 by 1 September; if the volume COGS gain is not real, concede less. **Do not pay the CM deposit** until terms 1 and 2 are in writing. If both are refused: decline.

#### Reasoning

**1. Missing substitution axis — STANDS, CHANGES THE VERDICT.** The strongest objection. The model ran DTC and retail as disjoint pools; a unit that migrates costs $84.68 and does not add to the fixed 120,000. Critically, the model's own flip cell ($299 pinned shelf) is the *maximum* substitution state — same price, better immediacy, 19% margin instead of 58%. The recommended concession was the poison. Also correct that 120,000 with full-credit seasonal returns is a consignment number, not a volume number.

**2. False precision (flat 10,500/qtr, "roughly 19%") — STANDS, DOES NOT CHANGE THE VERDICT.** Housewares Q4 concentration is real and the three-significant-figure impairments are unearned. But the $7.08M order of magnitude survives, and the decision turns on substitution and sell-through, not on which quarter the exposure lands in. I have widened the cells rather than rebuilt around this.

**3. Wrong compression (shelf price ≡ own-site ASP) — STANDS, PARTIALLY CHANGES THE VERDICT.** Correct that the clause is a floor, not a ceiling, and that T2/T3 imported a volume mechanism A5 refused to model into the price axis, then reported the result as a price loss. T2a was the honest row and was orphaned. But a reviewer overstates: a $50 national shelf gap does not leave DTC volume intact either. The effect is real; it belongs on the substitution axis, not the price axis. That relocation is the repair, and it eliminates the $6.3M headline.

**4. Retailer promo incentive vs. retailer margin — STANDS, CHANGES THE VERDICT.** The arithmetic is decisive: T3 costs the retailer $50/unit against $5.84/unit of Kettleworth co-op. A 4% co-op funds a 4% markdown. Sustained $199 EDLP on a 41%-margin hero SKU they paid to place is not a live row. A bounded end-cap event at $199 is live; eighteen months at $199 is not. The "decisive cell" of the original verdict collapses.

**4b. COGS sign error — STANDS, CHANGES THE MAGNITUDE.** Correct. If unit cost falls to ~$106 on tripled volume, that gain exists only in the signed world, worth ~$1.1–1.3M across 63,000 DTC units. The original booked a benefit of signing as evidence of harm, and its claim that "exclusions can only make the deal worse" is false.

The frame — treat this as an encumbrance of the core business, not a cash event — was right, and a reviewer never dislodged it; he confirmed it by finding a *larger* encumbrance. But the model's axes were wrong: it measured the price clause and missed the channel. I added a substitution axis and a sell-through axis, rescored T1 from "harmless" to "worst," moved the convergence effect off the price axis, and deleted the $299-shelf demand. The verdict word ("negotiate") is unchanged; the ask is inverted.

| | **A: Accept as written** | **B: Win $299 shelf floor** (original ask) | **C: Differentiated SKU @ $249, firm POs** | **D: Decline** |
|---|---|---|---|---|
| **SKU substitutability** | High — identical SKU, shelf price retailer-controlled | **Maximum** — identical SKU, identical price, store wins on immediacy | **Low** — distinct model/colorway; parity clause has no DTC SKU to attach | None |
| **Retail contribution, sell-through adjusted** | $2.33M @70% ST; $3.33M @100%; return freight NO DATA | Same, minus promo-driven sell-through | ~$2.3–3.3M, floor protected by firm POs / 10% return cap | $0 |
| **DTC impairment (18mo, base $7.08M ±8% for seasonality)** | −$1.6M to −$2.7M substitution; price-floor effect small (T3 unreachable per obj. 4) | −$2.7M+ substitution, price impairment ~$0 | −$0.3M to −$0.8M | $0 |
| **Volume-COGS benefit** | +$1.1–1.3M **if** unit cost falls to ~$106 — NO DATA | +$1.1–1.3M, NO DATA | +$1.1–1.3M, NO DATA | $0 |
| **Net 18-mo** | −$0.3M to +$1.7M, wide | **−$1.5M to +$0.6M — worst row** | **+$1.5M to +$3.3M** | $0, CAC rising 18%/yr |
| **Reversibility** | Medium — clause survival NO DATA | Medium | High — separate SKU, retire it | Full |
| **Excluded (unchanged):** $1.1M working capital on net-60 against $5.5M cash; ops lead's replenishment inexperience; CM deposit recoverability. All negative-only. A cash review gates any signature. | | | | |

- **Before model choice: `unexpected`** — whether this was an incremental channel or a restructuring of the core business. Consequence: I refused to score it as an ROI/margin comparison and went looking for the encumbrance.
- **After model choice: `unexpected`** — the parity clause looked like the permanent constraint on the profitable business. Consequence: the frame was built around price freedom.
- **What each caused:** the first classification was right and the second was right about *category* but wrong about *mechanism*. The frame revision moved the encumbrance from price to SKU identity: the hostage is not Kettleworth's ability to discount, it is the fact that the same $299 product sits in 1,100 stores at 19% margin. The old frame could not see a unit moving between channels, so it scored the pinned-$299 row as harmless when it was maximal cannibalisation. Optimising inside it would have produced a negotiation win that destroyed $2.7M.
- **What changed between them:** filling the cells did it. Writing "$27.74 vs $112.42 post-CAC" in adjacent columns with no arrow between them is what exposed the missing axis — choosing the model is what made the omission visible.

#### Predictions

- **70%:** the retailer agrees to a differentiated SKU or colorway by 31 October 2026.
- **55%:** the retailer refuses firm non-cancellable POs and offers a return cap between 8% and 20% instead.
- **65%:** if signed as written (Column A), DTC unit volume in the first full quarter of retail availability comes in more than 12% below the prior-year comparable quarter.

#### What would change my mind

If the retailer accepts firm, non-returnable POs on **100%** of the 120,000 units at $146 — making the $3.33M a contracted number rather than a consignment estimate — **and** verified unit COGS at volume falls **below $110**, I was wrong to make SKU differentiation the gating term, and I would accept the identical-SKU deal at a $299 shelf, treating substitution as a paid-for cost against $4.5M of secured contribution. Conversely, if the seasonal return right survives negotiation uncapped, I was wrong that this is negotiable at all, and I would decline outright.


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
