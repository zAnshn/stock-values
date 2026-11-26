# Human evaluation — case H01 (tier H)

Case 5 of 6. About 90 seconds.

---

## The decision case

You are CEO of Ninepin, a subscription entertainment company with 3.4 million subscribers on a single plan at 14.99 dollars a month. The plan bundles two things: unlimited mail-order physical game discs, two out at a time, and access to a cloud-play library streamed to consoles and PCs.

Your CFO has prepared an analysis. Disc fulfilment costs 6.10 dollars per subscriber per month and is flat; disc usage per subscriber has declined 4 percent year over year. Cloud-play costs 3.40 dollars per subscriber per month and is rising as licensing renews at higher rates. Last quarter, 71 percent of subscribers ordered at least one disc, 44 percent used cloud-play at least weekly, 29 percent used discs only, and 12 percent used cloud-play only.

The proposal: separate the offering into two products at 9.99 dollars each, with distinct brands, distinct websites, and distinct billing relationships. Someone who wants both pays 19.98 dollars, a 33 percent increase on today's price. Rationale, as presented:

Each business can then be measured, capitalised, and eventually divested or wound down on its own economics. Your COO is explicit that the disc business will decline for structural reasons and should not be inside the brand you want to be worth something in five years.

Two major publishers have indicated that cloud licensing terms improve materially if cloud is a standalone product rather than a line item in a bundle, worth an estimated 9 million dollars annually.

The CFO's model, built on price-elasticity estimates from two prior price changes, projects 6 percent subscriber churn from the change, recovered in ARPU within two quarters, with combined contribution up 21 percent by month twelve. The confidence interval on the churn estimate is 4 to 9 percent.

Not yet planned: how existing subscribers move to two accounts, whether payment details transfer, and what a subscriber sees when they log in the day after the change.

Do you split the products, split only the pricing, or keep the bundle? Decide.

---

## The answers

### Answer A

#### Recommendation
Do not migrate anyone. Launch the two standalone brands, entities and merchants of record for **new subscribers only** on 1 Feb 2026; close the $14.99 bundle to new entrants the same day and run it off. Offer legacy subscribers voluntary migration with a switching incentive, never a deadline. Sell a combined SKU at $16.99 on both properties. COO owns launch; CFO re-forecasts on a fixed/variable decomposition of the $6.10 by 30 Sep; General Counsel and the acquirer answer the price-triggered-consent question by 15 Sep; Corp Dev asks both publishers in writing this week whether a standalone SKU with a legacy bundle in run-off satisfies their terms. **Stop:** the big-bang switchover, the pricing-only split, and any plan pricing discs at $9.99.

#### Reasoning
**1. Missing cohort-and-time axis. Stands. Changes the verdict.** This is the decisive hit. The model's ten steps are scored cross-sectionally against a base of 3.4M moving simultaneously, so the structure cannot represent "close the bundle to new entrants and run the legacy base off." That option zeroes the exposed population at Steps 4–9 while still producing a standalone cloud SKU on day one. A model whose whole finding is "the switchover night is unsurvivable" that cannot express "have no switchover night" has the wrong shape. The mail-channel point (2.4M disc households have a ~100%-open notification channel; dormant subs do not) is correct and reinforces that notification is segment-specific, not one step.

**2. False precision on 8.5%. Stands. Does not change the verdict on its own.** The "even half" is invented and compared to a real CI as if commensurable; the 578k residual is a rounding artefact with a true band of roughly 490k–630k; R1/R2/R3 are unweighted and cannot license a total order across ten steps. All correct. But a reviewer own $26.9M unbundling figure rests on an equally invented 30% unbundle rate and an even split. Both numbers are illustrative. What survives objection 2 is that the original verdict had no quantitative footing — which is why I am not repairing it, I am replacing it.

**3. Step 3 compression / downgrade economics. Stands. Changes the verdict.** This is arithmetic from the case, not speculation: a dual user who unbundles to disc-only yields $3.89/mo against $5.49 today. Downgrade is not a "good outcome" cell. And the inversion is real — the original remedy removes exactly the friction that made unbundling costly, then presents a frictionless one-click drop to 1.428M people at the moment of a 33% increase. Pricing-only also hands $118M/yr of cuts against $85M/yr of increases: a ~$33M/yr revenue reduction before any behavioural response. Pricing-only is not conservative; it is the worst cell on the board.

**4. Consent caused by price, not entity. Stands as unresolved; it kills pricing-only but does not select the alternative.** A +33% change to a recurring negative-option mandate may itself require affirmative opt-in regardless of merchant continuity. Unverified either way. My recommendation is deliberately robust to the answer, because it does not force a price change on the existing base at all. The sub-objection on $6.10 being **flat** — the signature of an amortised fulfilment network, not a per-order cost — also stands and matters: pricing discs at $9.99 standalone against a largely fixed cost base is a 33% cut with no cost relief. **Unrecovered disc inventory** (≈2M discs in homes, held by an entity losing its billing consent) is a genuine missing cost line.

The execution-surface model was answering "can this be done to 3.4M people" when the live question was "which population is asked to do anything at all." Two objections (1 and 3) came from case facts the model structurally excluded, and both point the same way. I replaced it with a **cohort-exposure model**: options scored by who is forced to act, what the bundle economics do, and whether the strategic prizes survive.

| Option | Forced-action population | Net contribution effect, yr 1 | $9M licensing | Disc separability | Consent-event exposure | Unbundling exposure |
|---|---|---|---|---|---|---|
| A. Keep bundle | 0 | $0 | Forfeit | None | 0 | 0 |
| B. Pricing-only split (original verdict) | 3.4M (price change; consent status `NO DATA`) | **−$33M** before behaviour | `NO DATA`, likely forfeit | None (one entity) | 1.428M at minimum | **Maximal** — frictionless defection, disc-only downgrade = $3.89 |
| C. Full split, big bang | 3.4M; 1.428M twice | CFO: +21%; churn CI 4–9% excludes migration friction entirely | Yes | Yes | 3.4M | High |
| D. **Closed-cohort split** | **0 today**; opt-in only | New subs at full separate economics; legacy contribution held at $5.49 | Yes if publishers accept SKU-level standalone (`NO DATA`) | Yes — legacy bundle is a run-off book with a decay curve | 0 unforced | Low; bundle SKU stays priced |

Governing repair carried from objection 3: **any structure must retain a combined SKU below $19.98 — price it $16.99 — so the dual segment's cheapest path is never defection.**

**Flip cell: D · $9M licensing.** If publishers require the entire base off the bundle — not merely a standalone SKU in market — that cell goes to zero, and D loses its strategic payload. Then C-with-cohorting becomes correct.

- **Before model choice: `unexpected`.** Churn was modelled as price elasticity, but the change is a forced re-contracting event, not a price move — a different causal object.
- **After model choice: `expected`.** The question became how many of 3.4M survive a forced re-consent flow they never asked for.
- **Consequence of each.** The `unexpected` classification is the one I acted on: I revised the frame rather than optimising inside it. The old frame could only compare "everyone tonight" to "nobody," so it never scored the option where the forced population is zero — optimising inside it produced pricing-only, which is revenue-destructive and defection-maximising. The `expected` classification led the original author to sharpen a number instead (the 8.5%), which is exactly the error. I widened rather than sharpened: I refused to give point estimates for dormant-cohort migration completion, dual-user unbundling rate, or the fixed/variable split of $6.10, and I treat the CFO's 4–9% CI as inapplicable to any forced-migration path rather than as a bound.
- **What changed and why choosing a model revealed it.** Selecting an execution-surface lens made its exclusions legible — the $9M and the five-year brand value sat outside every cell — which exposed that the real variable was exposed population, not step friction.

#### Predictions
- 75%: at least one of the two publishers confirms by 30 Sep 2026 that a standalone cloud SKU sold to new subscribers qualifies, with the legacy bundle in run-off, for improved terms.
- 65%: counsel/acquirer conclude by 15 Oct 2026 that a +33% recurring increase requires affirmative opt-in for a material share of the base regardless of billing entity.
- 60%: voluntary migration uptake among legacy subscribers is under 15% in the first six months post-launch — confirming that any forced migration would have been a mass re-signup, not a price change.

#### What would change my mind
If both publishers state in writing by 30 Sep 2026 that the $9M requires **the entire subscriber base** off the bundle, I was wrong, and I would switch to executing the full split as one consent event — but sequenced cohort-by-cohort over 24 months with a $16.99 combined SKU and mail-channel notice to disc households, never as a single switchover night.


### Answer B

#### Recommendation

Separate the economics and the pricing. Do not separate the customer relationship — not this year. You can get two P&Ls, two capitalisation stories and a divestible disc asset without ever making a subscriber log in twice.

**Phase 0 (now–Oct 31).** CFO stands up two legal entities with transfer pricing, separate cost centres and separate contribution reporting. This delivers the COO's "measured, capitalised, divestible" requirement in full. Two websites are not required for two balance sheets.

**Phase 1 (now–Nov 30).** Head of Content gets written confirmation from both publishers on what "standalone" requires. Offer entity separation, a distinct SKU, distinct revenue attribution and a defined rev-share on cloud SKU revenue. If that clears, the $9M costs nothing.

**Phase 2 (Dec–Feb, 5% randomized cohort).** Two SKUs at $9.99 inside the existing account and existing billing relationship. Auto-map: disc-only → $9.99 (a price *cut*, a retention win on your most fragile cohort); cloud-only → $9.99; both → bundle at $16.99, not $19.98; dormant → hold at $14.99 grandfathered with an active choice offered. No new account, no card re-entry, no new domain. Measure 90-day churn by segment.

**Phase 3 (from Q2 2027).** Full brand and site separation only as the mechanics of an actual divestiture, where migration cost is priced into the sale and borne once.

**Stop now:** the two-websites/two-billing-relationships workstream, and the use of the CFO's elasticity model as the decision basis. It does not cover forced re-enrollment. Nothing ships until the day-after-login screen exists and has been tested.

Split the economics and the pricing; keep one account, one login, one card on file. CFO establishes two entities with transfer pricing by 31 Oct 2026. Head of Content secures written publisher terms by 30 Nov 2026 confirming whether entity-plus-SKU separation unlocks the $9M. COO ships two $9.99 SKUs plus a $16.99 bundle to a 5% randomized cohort by 15 Dec 2026, with automatic mapping and zero payment re-entry; general rollout Mar 2027 conditional on cohort results. Stop the dual-site and dual-billing build immediately. Revisit full customer-facing separation only as part of a signed disc divestiture, not before.

#### Reasoning

Segment the base: 29% disc-only (986k), 12% cloud-only (408k), 42% both (1.43M), and **17% — 578k subscribers, $104M/year — who used neither product last quarter**. That last group pays by default and has never made a decision about Ninepin. The CFO's elasticity estimates come from two prior *price changes*, where the subscriber's default action was to do nothing. A split with two brands, two sites, two billing relationships makes the default action *impossible*. Every subscriber must re-choose and, if payment doesn't transfer, re-enter a card. That is a different class of event, and the 4–9% interval is calibrated on the wrong one. Payment re-entry alone routinely costs double digits.

Second: the $9M licensing gain is worth 4 points of churn (1% churn = 34k × $5.49 contribution × 12 = $2.24M/yr). It does not by itself pay for the split. The real prize is the $19.98 both-segment uplift: 1.43M × $2.99 × 12 = **$51M/year**, and that is precisely the segment being asked to absorb a 33% increase.

Third: nobody has established that publishers need a *consumer-facing* split. "Standalone product" may be satisfied by a separate legal entity, separate SKU and separate revenue reporting. That is worth finding out before spending 6–9 points of base on it.

#### Predictions

- 70%: at least one of the two publishers accepts entity-plus-SKU separation without a consumer-facing brand split, by 31 Dec 2026.
- 80%: in the 5% cohort under the no-re-entry design, 90-day incremental churn is below 4% — beneath the CFO's lower bound — measured against a matched holdout, by 31 Mar 2027.
- 60%: combined contribution is up between 10% and 16% at month twelve (Feb 2028), short of the 21% the proposal projects, because $16.99 replaces $19.98.

#### What would change my mind

If the 5% cohort shows 90-day incremental churn above 9% by 31 Mar 2027 despite no account or payment friction, then price sensitivity — not migration friction — is the binding constraint, I was wrong, and I would abandon price separation entirely: hold the bundle at $14.99, take only the entity separation and whatever licensing gain it unlocks, and prepare the disc business for a trade sale on current pricing. Conversely, if that cohort shows both-segment churn below 5% at $16.99, I raise the bundle toward $19.98 in the general rollout.


### Answer C

#### Recommendation
Do not split the existing base. This week, CEO personally asks both publishers, in writing, whether improved terms attach to a standalone cloud SKU sold to new subscribers while the legacy bundle runs off; CFO decomposes the $6.10 into fixed and variable by 15 Oct 2026; General Counsel and the acquirer rule on whether a +33% and a +13% recurring increase each require affirmative opt-in, by 30 Sept 2026. Meanwhile, COO closes the bundle to new entrants effective 1 Nov 2026 and launches three SKUs on separate brands/entities/MORs — cloud $9.99, disc priced only after the cost decomposition (not $9.99 by default), combined $16.99 sold on both properties. Existing 3.4M keep $14.99 and are migrated only by voluntary, incentivised opt-in, cohort by cohort, disc users notified via the disc mailer. **Stop:** the CFO's switchover-night model, the $19.98 combined price, and all work on big-bang migration mechanics.

#### Reasoning
**1. Missing cohort-and-time axis.** *Stands. Changes the verdict.* This is the decisive objection. The model's ten steps are scored against a single population moving at one moment, so its option set is "everyone tonight" vs. "nobody, ever." Closing the bundle to new entrants and running the legacy base off gives Steps 4–9 an exposed population of zero on day one, delivers the standalone cloud SKU the publishers named, and gives the COO exactly the separable, decaying disc book he asked for. The model's own logic recommends it; its shape prevented it from being scored.

**2. False precision on 8.5% / "near-total" / 578,000.** *Stands. Does not, by itself, change the verdict.* a reviewer is right that "even half" is invented in prose by a document that refused to put numbers in cells, and that the residual's honest band is ~490k–630k. But the load-bearing point survives without the number: any affirmative-action step converts a dormant passive payer from retained to lost, and dormant migration completion is unmeasured. The correct repair is to stop quoting 8.5% and to make the dormant cohort a population you never ask to act — which objection 1 already does. Correct, pedantic in effect.

**3. Step 3 compression / downgrade economics.** *Stands. Changes the verdict.* Affirmatively backwards, as claimed. A dual user who unbundles to disc-only yields $3.89 vs. $5.49 today. A frictionless two-SKU structure with no combined SKU is a one-click cancel button on half the bundle, shown to 1.428M people at the moment you raise their price 33%. And it is worse than a reviewer states: if the $6.10 is largely fixed (objection 4b), a dual user dropping to cloud-only doesn't release $6.10 either, so *both* unbundling paths destroy contribution. The remedy is structural, not framing: a combined SKU must exist, priced below $19.98.

**4. Consent caused by price, not entity.** *Stands as a live unknown. Changes the verdict conditionally, and is cheap to resolve.* The original model asserted entity continuity ⇒ consent continuity. For a +33% recurring increase that is not safe. Note the asymmetry it missed: the $5.00 *decrease* to 1.972M subscribers needs no opt-in; only the dual segment's increase does. That means consent exposure is a function of the combined-SKU price, which is a lever, not a fact.

**4b. $6.10 flat ⇒ fixed, not variable.** *Stands. Changes the verdict.* "Flat while usage fell 4%" is the signature of an amortised fulfilment network. Pricing disc standalone at $9.99 against a non-scaling cost base is a 33% price cut into fixed cost. This alone disqualifies the original pricing-only recommendation.

The journey map was the wrong frame, not a damaged one. It could not represent time, cohort, or contribution — and objections 1, 3, and 4b each land on a dimension it structurally lacks. Repairing it would mean adding three axes, which is building a different model. Replacing it: a **cohort × path contribution model**, with switchover friction demoted from frame to one input.

Contribution today: $14.99 − $9.50 = $5.49/sub/mo. Disc cost treated as **fixed-dominant** (per 4b) unless decomposed.

| Cohort | n | Path under **recommended** structure | Switchover steps exposed | Contribution/mo | Basis |
|---|---|---|---|---|---|
| Disc-only | 986k | Stays on legacy $14.99; may opt in to disc SKU | 0 (none forced) | $5.49 held | Case 29% |
| Cloud-only | 408k | Stays on legacy; incentivised opt-in to cloud entity | 0 forced; 1 acct + 1 consent if opting in | $5.49 → $6.59 if migrated | Case 12% |
| Both | 1,428k | Stays on legacy; combined SKU at $16.99 offered on migration | 0 forced; 1 acct + 1 consent on opt-in | $5.49 → $7.49 if migrated at $16.99 | Case 42% |
| Neither | 578k (band 490–630k) | **Never asked to act** | 0 | $5.49 held | Residual, A1 |
| New subscribers | flow | Two standalone SKUs, separate brands/entities/MOR, + $16.99 combined | n/a — no migration | $6.59 / $3.89 / $7.49 | Case pricing |
| Publisher terms | $9M/yr | Conditional on cloud existing as standalone SKU | n/a | `NO DATA` — does it require the *base* off the bundle? | Case wording only |
| Disc fixed/variable split | — | Determines whether $9.99 disc SKU is viable | n/a | `NO DATA` | "flat, usage −4%" |
| Legal consent trigger | 1.428M | Only the dual segment; $16.99 = +13%, not +33% | Step 6 only if triggered | `NO DATA` | Card-network/negative-option rules |

**"Publisher terms · does the $9M require the existing base off the bundle, or only a standalone cloud SKU?"** If publishers require the whole base migrated within ~12 months, run-off is too slow, and I switch to a forced cohort migration on a hard 9-month schedule with the $16.99 combined SKU — accepting one consent event to take the $9M.

#### Predictions
- 75%: counsel or the acquirer confirms a +33% recurring increase requires affirmative opt-in in at least one major market regardless of billing entity, by 30 Sept 2026.
- 70%: CFO's decomposition finds ≥50% of the $6.10 does not vary with volume, by 15 Oct 2026.
- 60%: at least one of the two publishers confirms the improved terms attach to a standalone SKU without requiring the legacy base migrated, by 31 Oct 2026.

#### What would change my mind
If both publishers state that the $9M requires more than 60% of cloud users off the bundle within 12 months, or if voluntary opt-in migration runs below 15% of the dual segment in the first two quarters after 1 Nov 2026, I was wrong, and I would switch to a forced cohort migration on a hard 9-month schedule at $16.99 combined — one consent event, taken deliberately.


### Answer D

#### Recommendation
Split the pricing, not the products. CFO and CPO own it: one account, one login, one billing mandate, two entitlement lines on the bill — Discs $9.99, Cloud $9.99 — with single-product users auto-mapped to the line they actually used and dual users offered a $17.99 combined line. Announce by 2026-10-01, effective at each subscriber's next renewal from 2026-11-01. Stop today: the two-brand, two-website, two-billing-entity workstream and the divestiture-prep spend. Separately (and outside this model's sight): instruct the GC to test with both publishers whether a contractual standalone SKU with separate reporting and P&L unlocks the $9M without a separate billing entity.

#### Reasoning
Granularity: one subscriber-facing step, from notice email to second successful charge. Steps cut individually.

**Conversion note:** the case gives no numeric drop-off for any step. Every drop-off cell is therefore `NO DATA` except where a case fact fixes it structurally. Support-contact volume and recoverability are ordinal (None/Low/Med/High/Total); I converted case qualitatives as follows: "not yet planned" → High support volume (undefined states generate contacts); "re-consent required" → drop-off is *structural, not elastic*; "used neither product last quarter" (17%, ~578k) → Low recoverability, because they have no usage reason to complete a re-signup.

| # | Step | Population | Drop-off probability | Recoverability if abandoned | Support contacts |
|---|---|---|---|---|---|
| 1 | Notice email delivered/opened | 3.4M | NO DATA | Total (re-send) | Low |
| 2 | Understand they must now buy one or two things | 3.4M | NO DATA | High | **High** — price framing: dual users see 19.98, +33% |
| 3 | Choose product(s) | 3.4M | NO DATA | High | Med |
| 4 | Create account on new site A (discs) | ~2.41M (71% disc users) | NO DATA | Med (win-back) | Med |
| 5 | **Re-enter payment credentials, site A** | ~2.41M | **NO DATA, but structurally non-zero and not estimable from prior price changes** (binding constraint: credentials cannot silently transfer) | Med | **High** |
| 6 | First charge succeeds, A | ~2.41M | NO DATA | Med | Med |
| 7 | Create account on new site B (cloud) | ~1.50M (44% weekly) | NO DATA | Med | Med |
| 8 | **Re-enter payment credentials, site B** | ~1.50M | **NO DATA, structurally non-zero — second independent gate** | Low (already paying once; second friction lands on an already-annoyed user) | **High** |
| 9 | First charge succeeds, B | ~1.50M | NO DATA | Med | Med |
| 10 | Dual users complete *both* legs | ~1.43M (42%) | Compounded across steps 4–9 | Low | High |
| 11 | Neither-product users (100−71−12−17 residual) hit any gate | ~578k (17%) | NO DATA — but no usage reason to re-consent | **Low** | Low (they just stop) |
| 12 | Day-after login on old app/site | 3.4M | NO DATA | NO DATA | **High** — case: "not yet planned" |
| 13 | Second successful charge, A (month 2) | survivors | NO DATA | Low (price shock realised) | Med |
| 14 | Second successful charge, B (month 2) | survivors | NO DATA | Low | Med |

**Deliberately excluded (I am not using these):** the $9M publisher licensing uplift; the five-year brand/divestiture value. The model cannot see them and I will not smuggle them in.

**What the model hides:** whether the split creates strategic value at all if executed perfectly.

Cells 5 and 8 carry it. The binding constraint says payment credentials cannot silently transfer — re-consent is required. The CFO's 6% (CI 4–9%) comes from price-elasticity of two prior price changes, which were changes *inside an existing billing mandate*. Those events contained zero re-consent gates. The proposed change contains one gate for 1.98M single-product users and two independent gates for 1.43M dual users — roughly 3.9M re-consent events. The projection is measuring a different mechanism from the one the journey map surfaces, so 4–9% is not a confidence interval on this change; it is an unanchored number.

Cell 11 compounds it: ~578k subscribers used neither product last quarter and have no reason to re-consent at all. That single cohort is 17% — nearly twice the top of the CFO's interval — and it converts from passive revenue to zero at the first gate.

Cell 12 is unplanned by the case's own admission, at 3.4M-subscriber scale.

Counting gates: keep bundle = 0. Split pricing only (one account, one login, one existing billing mandate, two priced entitlement lines) = 0 gates, and captures the ARPU without touching cells 4–10. Full split = 2 gates plus an undefined day-after. **Split only the pricing.**

**Where a different framing flips this.** A publisher-deal-economics model would likely say full split: the $9M is contractually conditioned on standalone status and is invisible here. A five-year brand-valuation model would also say full split. Both would treat switchover attrition as a one-time cost. I am declaring the disagreement rather than resolving it.

**Flip cell:** Step 5 / 8 — "payment credentials cannot silently transfer; re-consent required." If credentials can migrate under the existing mandate (network tokenisation, same merchant of record, dual brands under one legal entity), all gates collapse, the CFO's elasticity data becomes applicable again, and the full split becomes survivable.

#### Predictions
- 80%: 12-month churn attributable to the repricing lands at or below 9% (top of the CFO's CI) by 2027-11-01.
- 85%: the ~578k neither-product cohort churns at ≥2× the blended rate within two billing cycles of their repricing.
- 60%: publishers agree to standalone-SKU terms worth ≥$5M/year without a separate billing entity, by 2027-03-31.

#### What would change my mind
If the payments team demonstrates, in a live 50,000-subscriber cell by 2026-10-15, that credentials migrate to a second billing entity with re-consent abandonment below 3%, I was wrong, and I would switch to the full two-brand split with the $9M and the five-year brand case back in scope.


### Answer E

#### Recommendation
Climb to **Rung 2 and stop there. Do not split brands, websites, accounts, or billing.** By **30 Sept 2026**: CFO delivers a fixed/variable decomposition of the $6.10 (target: what does disc cost at 1.7M subs?) and stands down the 6% churn model as out-of-reference-class. By **31 Oct 2026**: General Counsel + Head of Content incorporate a cloud licensing entity with non-bundled revenue reporting and put the $9M to the two publishers **at R2**, in writing, asking explicitly whether a separate consumer brand is required. By **1 Dec 2026**: launch a 200k-subscriber test — two priced modules ($9.99/$9.99, bundle $17.99), one login, one card, no migration — measuring 90-day churn by segment. **Stop:** all brand, domain, and billing-migration workstreams, today.

#### Reasoning
**Decision type.** This is *not* one decision. It is an **irreversible architecture commitment (account/brand/billing split) bundled with a reversible price experiment and a negotiation under information asymmetry (publishers)**. The label matters: pricing can be rolled back in a billing cycle; forcing 3.4M subscribers to create two accounts and re-enter payment details cannot. Subscribers who fail to migrate do not come back on reversal. The proposal as written buys an irreversible option-destroying step to obtain benefits ($9M licensing, carve-out optionality) that may be obtainable at reversible rungs.

**Information regime.**
- *Known:* price ($14.99), base (3.4M), usage mix (71/44/29/12), allocated unit costs ($6.10 / $3.40), CI on churn (4–9%).
- *Estimated:* 6% churn, $9M licensing uplift, +21% contribution at month 12 — the churn figure is estimated **from the wrong reference class** (two prior *price* changes, no forced re-registration event).
- *Unknowable now:* how the 42% dual-users respond to +33%; migration drop-off; what the 17% who used **neither** product last quarter do when forced to choose; the **cost behaviour of disc fulfilment below current scale**.
- *Binding scarcity:* **option value**, not money. The company is solvent and the bundle is profitable ($5.49/sub/mo contribution ≈ $224M/yr). Nothing forces the irreversible step this quarter.

**Name: Unbundling Ladder with an Irreversibility Gate.**

**Axes**
1. **Rung** — degree of separation, four ordered steps, from bundle to full corporate/consumer split.
2. **Value captured** — incremental annual contribution obtainable *at that rung and no lower*.
3. **Value at risk** — annual contribution lost at that rung from churn plus stranded fixed cost.
4. **Reversibility** — months to undo × share of lost base recoverable.

**Granularity.** Four rungs, because four is the number of distinct *irreversibility classes* (price / internal P&L / legal-entity / consumer-identity); finer cuts don't change what can be undone. Subscribers cut into the four segments the data supports (disc-only 29%, both 42%, cloud-only 12%, neither 17% — derived: 71−29=42 both; 100−29−42−12=17 neither). Unit: **annualised contribution dollars, per rung**.

**Exclusions.**
- *Five-year divestiture valuation of the cloud brand.* Excluded: it is a NO DATA multiple on a business whose standalone economics are unproven, and **Rung 2 already preserves the carve-out**, so it does not discriminate between options.
- *Competitive response / market share.* Excluded: no competitor facts are given, and the dominant risk here is self-inflicted migration friction, which is endogenous.
- *Content cost inflation beyond the stated cloud rise.* Excluded: applies identically to all four rungs, so it cannot move the ranking.

| Cell | R0 Keep bundle | R1 Price split, one account | R2 R1 + separate P&L, legal entity, licensing counterparty | R3 Full split (brands, sites, billing, accounts) |
|---|---|---|---|---|
| **What changes for the subscriber** | Nothing | Two line items, one login, one card, bundle price | Same as R1 | Two logins, two cards, two brands; **migration mechanics NO DATA** |
| **Value captured (annual)** | $0 | Mix optimisation on 17% non-users + 29/12% single-product users: **NO DATA (needs test)** | + up to **$9M** publisher terms (qualitative "improve if standalone" → placed at R2, since the stated condition is "not a line item in a bundle," which a separate entity/contract satisfies; **unverified whether R3 required**) | + brand separation for the COO's five-year story: **NO DATA in $** |
| **Value at risk (annual)** | Cloud licensing drift; disc decline −4%/yr usage | ~$0–$13M (price-only churn, reversible) | Same as R1 | **6% churn = 204k subs ≈ $13.4M**, CI 4–9% ≈ $9–20M — *plus* stranding below |
| **Stranded-cost exposure** | None | None | None | Disc pool = 3.4M × $6.10 × 12 = **$249M/yr, described as "flat" while usage fell 4%** → largely fixed. If disc product retains ~1.7M (29% disc-only + half of "both"), cost/sub → **~$12.20 vs $9.99 price = negative unit margin** |
| **42% dual-users facing +33%** | n/a | Not exposed (bundle price held) | Not exposed | Fully exposed; elasticity for a *simultaneous +33% and forced re-registration*: **NO DATA** |
| **17% who used neither** | Passive payers, $5.49 contribution each ≈ **$67M/yr** | Retained | Retained | Must actively choose twice; highest drop-off risk; **not in CFO's elasticity model** |
| **Reversibility** | n/a | 1 billing cycle, ~100% recoverable | 1 quarter, ~100% | 12+ months, **~0% of non-migrated base recoverable** |

Three cells drive it. (a) **Stranded cost**: $6.10 is flat while usage fell 4% — that is the signature of fixed cost. Splitting sets the disc product's price at $9.99 against a per-subscriber cost that *rises* as the product shrinks. R3 doesn't reveal the disc unit's economics, it destroys them. (b) **The $9M is placed at R2, not R3** — the publishers' stated condition is "standalone product, not a bundle line item," which a separate contracting entity satisfies; nobody has tested whether a consumer-facing brand is required. (c) **The 17%-plus-migration cell is empty** in the CFO's model, and it is the largest single contribution pool exposed ($67M/yr from non-users alone).

**The cell that flips the verdict:** *disc fulfilment cost fixity*. If $6.10 is ≥80% variable — falls dollar-for-dollar with subscriber count — the disc standalone clears $3.89/sub and full separation becomes defensible.

#### Predictions
`75%: publishers confirm ≥$6M of the $9M is available at Rung 2 (separate entity, no separate consumer brand) by 31 Jan 2027.`
`70%: in the no-migration price-split test, 90-day incremental churn is below 4% — inside the CFO's lower bound — by 31 Mar 2027.`
`65%: CFO's decomposition shows <60% of the $6.10 is variable, implying disc unit cost above $9.99 at 1.7M subscribers, by 30 Sept 2026.`

#### What would change my mind
If the cost decomposition shows **≥80% of the $6.10 is variable** *and* both publishers confirm in writing that the $9M requires a **separate consumer brand**, by 31 Jan 2027, I was wrong — I would execute the full R3 split, sequenced cloud-first with automatic account provisioning and card-on-file transfer, targeting Q3 2027. Conversely, if test-cell 90-day churn exceeds **9%** (the CFO's upper bound) without any migration friction, I abandon separation entirely and hold the bundle.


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
