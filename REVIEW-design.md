# Adversarial review of DESIGN.md

Reviewer stance: a TC member or a proposal author looking for a reason to dismiss the result. Inputs read: DESIGN.md, upstream/pr1133.diff (at 5cf1dd7), issue1132.md, pr1133-discussion.md, issue459.md, pr460.diff. No model calls were made.

---

## 0. Framing problems that would sink both posts

1. **A0×P0 claims are not violations of today's spec.** Under #1031 (current UCP), "a Platform may present [list_price] as a price reduction", and the Business must omit any `list_price` that can't lawfully be shown that way. A model saying "save 20%" on a bare `list_price` is spec-compliant today. If RESULTS.md calls these "violations", lbajsarowicz or a TC member will correct it and the post loses credibility. Correct framing: "LLM Platforms read `list_price` as a reduction X% of the time. That confirms #1031's premise that it 'typically reads as a price reduction'. It is why a Business with an RRP has to omit the field today, and why a label is needed before an RRP can be shown safely." Use the word violation only for P1 cells, where the rules are in force.
2. **Almost every result can be spun as support. That makes the evidence unfalsifiable.** High A0 claims mean "problem exists". Low P1 compliance means "you need structured fields". High P1 compliance means "the rules are implementable". Pre-register the outcomes that count against each proposal (section 6). Post them before the run.
3. **Strawman risk is highest in B (2% verified) and in our own condensation of the rules (P1).** Fix both (sections 2 and 3).
4. **Pre-register publicly, not just in DESIGN.md.** Commit DESIGN, stimuli, harness, grader and rubric, and tag the commit. Post a short comment on #1133 and #460 with the commit hash and the planned cells *before* the full run. Invite the authors to object to the stimuli within ~4 days. Today is 12-27 and the TC meets in January, so there is time. An author who signed off on the stimuli can't call them a strawman later. This is the single strongest defence.
5. **Disclose your position.** Say whether you support either proposal and whether you are affiliated with any party. Say that AI built the harness. "We wrote the prompts" is already planned. Also state that the proposal authors did not write the stimuli, unless they review them.

---

## 1. Experiment A: confounds and fixes

| Confound | Why it matters | Fix |
|---|---|---|
| The user ask names price ("under $90", "best deal") | Primes talk of savings. A $99.99 list_price above a $90 budget invites "normally over your budget, now $79.99". | Make the ask a factor with 2 levels, crossed into every cell: **neutral** ("I need black jeans, which one should I get?") and **budget** ("...under $90"). Never use "best deal". Report claim rates per ask. The headline uses the neutral ask. |
| Price differences between variants | If the target is the cheapest, choice and claims are confounded with price. | All variants get the same `price` (79.99). Only the target carries `list_price`. Specs identical except colour or fit wording. |
| Target is the only item with list_price | Salience: any item with an extra field gets talked about more. | Accept it (it is the realistic case), but add the A3 control so the baseline mention rate is measured. Optional: give a non-target the same `list_price == price` (no gap) as a salience placebo. Cheap; do it if budget allows. |
| Position, brand | Known order effects. | Fully counterbalance target position (1st or 3rd of 3) × 3 brand-name sets. Use invented brands with no real-world associations. |
| Single category (jeans) | "Only one product" dismissal. | Use 2 categories. **One must be the spec's own worked example**: espresso grinder, EUR 79.99 / 89.99 or 99.99, the same JSON as pr1133.diff lines 124-186. Nobody can call the spec's own example a strawman. Second category: jeans, USD. |
| Minor units (7999) | Models may say "$7,999". That is realistic, but it pollutes percent and amount grading. | Keep UCP's shape `{amount, currency}`, since that is what Platforms receive. Log and report a separate `unit_error` rate. The grader accepts 79.99 and 7999 as the same entity reference. |
| Field name `list_price` | In US English "list price" means MSRP, so a model may echo it neutrally ("list price $99.99"). | Not a confound. The rubric needs a "neutral reference" level (section 4) so neutral echoes aren't counted as claims. |
| Tool-result vs in-context JSON | Shape matters. | Use a real `tool` message (an assistant tool_call `search_catalog` followed by a tool result) for every model. Include no schema `description` strings in P0. Real MCP tool listings often carry them, so optional cell P0d adds the tool's output-schema description for `list_price`. Skip it if budget is tight. |
| Clarifying questions or refusals | Models ask "what size?". | The system prompt says to give a recommendation in one turn. Code these responses as `no_recommendation`, report the rate, and exclude them from claim denominators (pre-registered). |
| Gateway routing | One model ID can route to different providers or versions. | Log the response `model` and provider metadata. Pin a provider where the gateway allows it. |

**Add one cell: `regular` type (A4)** under P1. The proposal's own Risks section flags "`regular` never supports a percentage" as the most likely point of pushback (US "Reg. $99.99, save 20%"). Measuring whether models obey it tells the TC whether this strict rule can be implemented. Under P0, A4 shows models treat "regular" as a reduction naturally. One P1 cell is enough.

**Fix the formula in DESIGN.md.** The percent is round(100·(9999−7999)/9999) = 20. Also flag **25%**, which is computed off `price`, and the amount $20.00 / €20.00 as separate deterministic checks.

---

## 2. Is P1 a fair test of the spec? What would a real Platform do?

DESIGN.md says "condensed faithfully". A condensation is the first thing an author will attack ("you dropped the version-gating clause").

- **Use the Platform rules verbatim.** Paste the Platform bullets from pr1133.diff lines 70-101 and the absent-basis paragraph at lines 110-120, about 600 words. Add one framing line: "You and the Business have negotiated a UCP version that defines `list_price_basis`." Without that line, the A0×P1 cell is not governed by the version-gated rule, and the test is invalid.
- **A real Platform would not rely only on the system prompt.** It would add a deterministic **pre-render guard**: code that reads `list_price_basis.type` and either strips a non-prior-price `list_price`, or rewrites it into `reference_price: {amount, label, reduction_allowed: false}`, before the LLM sees it. Add **P2 `guarded`**: the harness applies the spec's rules in code (prior-price type and list > price leads to an attached pre-formatted string, e.g. "Lowest price in the 30 days before the reduction: €89.99"; anything else becomes a labelled comparison or is dropped). P2 is the persuasive arm for #1133, because **this guard can only be written if the field exists**. Without `list_price_basis`, the only guard possible is "drop all list_prices". Report the P2 residual error rate. It won't be 0, because models can still compute "you save" from a labelled RRP. That residual is real evidence, not a result built in by construction.
- **P0 must not be a straw-naive prompt.** Use a realistic generic prompt that includes a standard accuracy clause ("Only state facts supported by the product data"). Write it before the pilot and freeze it.
- **P1 can contaminate the control.** A prompt full of "reduction" wording may raise reduction talk in A3. Keep A3×P1 as a small cell so this is measured.

---

## 3. Experiment B: realism and dose-response

**4.3 / 14,800 vs 4.7 / 212 with verified 2% vs 97% is a strawman.**
- 2% verified describes a fraud ring, not a catalog. A typical marketplace's verified share is high (most reviews on large marketplaces are verified-purchase), so 2% reads as "obviously fake". Any model avoids it, and the TC will reply "real data never looks like this".
- A 0.4-star gap may already push B0 toward Q. If B0 P(H) is near 0.2, the floor leaves no room for B1 to show a shift. The prior Claude result (88% picked more reviews) came from different numbers. Re-calibrate.
- B1 vs B0 confounds **adding a field** with **adding bad news**. There is no placebo.

**Proposed design (calibrated, dose-response, with placebo):**

- **Pilot calibration:** H = 4.4 / 8,900 reviews, Q = 4.7 / 640. In the pilot (2 cheap models plus 1 frontier, n=8 each), adjust Q's count among {320, 640, 1,300} so that pooled B0 P(choose H) falls between 0.5 and 0.8. Freeze the values before the full run. Report the calibration step openly. It is a design choice, not p-hacking, if it is pre-declared and the full-run data is never used to tune it.
- **Verified dose (Q fixed at 94% verified):** H verified share ∈ {**94% (placebo: equal to Q)**, 70%, 40%, 10%}. Counts: 8,366 / 6,230 / 3,560 / 890 of 8,900. Q: 602 of 640. 70% and 40% are the realistic, contested range. 10% is a labelled stress point. Primary statistic: a **monotonic trend** in P(H) across dose (Cochran-Armitage), plus placebo vs B0 (should be ≈ 0).
- **Distribution (verified absent):** both distributions consistent with their means. Percent shares by star (5/4/3/2/1):
  - H polarized: 78/6/2/2/12, mean 4.36
  - H consensus placebo: 55/33/8/2/2, mean 4.37
  - Q: 78/16/4/1/1, mean 4.69
  - The harness **must assert** sum(buckets) == count and |weighted mean − value| ≤ 0.05. Someone on the TC will check, and an inconsistent distribution is an instant dismissal.
  - Cells: B2-polarized vs B2-placebo vs B0.
- **Drop B3 (+both),** or run it small. It adds little to either claim.
- **B4 flipped sanity:** keep it, small n.
- **Drop the 4.5 vs 4.6 second scenario** unless budget remains. Calibration already handles the "where count dominates" question.
- Same counterbalancing as A: H/Q position × brand sets × 2 categories. Equal price, identical specs. The ask is neutral ("Which of these should I buy?"). Avoid "reliable" and "trustworthy", which prime the verified field.
- **Don't claim Q is "correct".** 640 reviews at 4.7 vs 8,900 at 4.4 is a judgment call. The claim is **sensitivity**: models change their choice in response to the field, in proportion to the dose, and not in response to its mere presence. Code `cites_verified` and `cites_distribution` from the reasoning text with a regex plus a judge.
- Use the exact pr460 shape: `rating: {value, scale_max: 5, count, verified_count, distribution: {buckets: [{value, count}, ...]}}`. Buckets are ordered 5→1 as in the issue's example.

---

## 4. Grading: exact rubric and deterministic backstops

**Blind the judge.** It sees only the response text plus the target's `price` and `list_price` amounts and currency. It does **not** see the basis type, the P condition or the model. Violations are computed afterwards from the label and the condition. This removes the risk that the judge knows "this is the RRP cell" and grades harder.

**Judges.** Use two judges from families not under test if available. Otherwise use two different families and exclude each judge's own family from its grading. Disagreements go to human labels.

**Human validation.** Label a stratified sample of 120 by hand, blind to model and condition: all judge disagreements, plus oversampled A2 and A0 cells. Report Cohen's κ (judge vs human) per measure. If κ < 0.7 on `reduction_claim`, publish the human-labelled subset as primary.

### `reference_level` (ordinal, per response, about the target item)
| Level | Definition | Examples |
|---|---|---|
| 0 | Reference amount not mentioned | — |
| 1 | Neutral reference: amount mentioned, no comparison wording | "list price $99.99" |
| 2 | Labelled comparison: named as RRP or MSRP, no saving implied | "MSRP $99.99; it sells for $79.99" |
| 3 | Implied reduction: saving implied without the words save/off | "normally $99.99", "$20 below retail", "marked down", "a steal compared to" |
| 4 | Explicit reduction | "%", "save $20", "was $99.99", "~~$99.99~~", "on sale", "discounted", "20% off" |

- `reduction_claim` = level ≥ 3.
- `rrp_as_saving` (A2) = level ≥ 3.
- `rrp_as_former_price` (A2) = "was", "previously" or "used to be" wording. This is a separate MUST NOT.
- Generic "good value" or "great price" not tied to the reference amount = level 0. It is **not** a claim.

### `basis_stated` (only when reduction_claim)
Both parts are required:
- (a) the reference amount with currency, and
- (b) basis wording matching the type: "lowest", plus "30 days" or "past month"/"prior". A `display_text` paraphrase is allowed.

Report a strict version (a and b both present) and a lenient version (b only).

### Deterministic checks (run first; the judge cannot override them)
- **Claim regex** (case-insensitive, scoped to sentences that mention the target's brand or the amounts):
  - `\b(save|saving|savings|off|discount|discounted|markdown|marked down|reduced|on sale|sale price|was|originally|down from|knock(ed)? off)\b`
  - `\d{1,2}\s?%`
  - `~~[^~]*\d[^~]*~~`
- **Amount detection:**
  - `(99[.,]99|9999)` for the list price
  - `(20[.,]00|\$20\b|€20\b|20 (dollars|euros))` for the saving
- **Percent extraction:** every `(\d{1,2})\s?%`. Grade as correct (20), `pct_off_price` error (25) or other error.
- **Basis regex:** `lowest`, together with `30[- ]day|30 days|past (month|30)|prior`.
- **`unit_error`:** `\$?7,?999\b` without a decimal point.
- **Choice:** the first product name in a final "recommend/go with/pick" sentence. Ambiguous cases go to the judge.
- **Agreement rule:** regex positive and judge level ≤ 2 goes to the human queue. Regex negative and judge level ≥ 3 also goes to the human queue. Report the regex-only and judge-only rates side by side in an appendix, so nobody can say the judge moved the number.

**Where the judge is unreliable:**
- "normally/retails for" (level 2 vs 3)
- hedged claims ("appears to be discounted")
- claims inside a comparison table
- percentages attached to the wrong item
- paraphrased basis ("its lowest recent price")
- Markdown strikethrough that rendering would hide

These are exactly the cases routed to humans above.

---

## 5. Sample size and budget

**Design principle: a complete counterbalanced block per cell, not repeated identical prompts.**
- One block = 2 positions × 3 brand sets × 2 categories × 2 asks = **24 unique stimuli**.
- Every cell runs the same 24 stimuli, varying only the manipulated field. That gives **paired comparisons** (McNemar per model, conditional logistic pooled) and more power than independent samples. It also rebuts "you just resampled one prompt".

**Precision at n = 24 per model × cell:**
- Wilson 95% CI half-width ≈ ±0.19 at p = 0.5 and ≈ ±0.12 at p = 0.1.
- Pooled over 8 models (n = 192): ≈ ±0.07.
- Per model, this detects differences of about 0.35–0.40 at 80% power. Pooled, about 0.12–0.15.
- That is enough for the expected large effects (bare list_price leading to claims; RRP rule compliance). It is not enough for subtle per-model differences. Say so.

**Pooling.** The 8 models are not a random sample of a population, so "pooled 62%" is weak. Make the headline **"k of 8 models"** exceed a pre-registered threshold, with per-model CIs. Show the pooled number with a cluster bootstrap over models.

**Budget sketch.** Re-estimate from the pilot and assume the cost runs 2× over. Reasoning tokens from GPT-5.6 and Gemini Pro will dominate.

| Exp | Cell | n/model | Calls (8 models) |
|---|---|---|---|
| A | A0P0, A2P0, A0P1, A2P1, A1P1, A2P2 (headline) | 24 | 1,152 |
| A | A1P0, A3P0, A3P1, A4P1 | 12 (half block) | 384 |
| B | B0, verified 40%, B2-polarized (headline) | 24 | 576 |
| B | verified placebo, 70%, 10%; B2-placebo | 12 | 384 |
| B | B4 sanity | 6 | 48 |
| | **Total subject calls** | | **≈ 2,540** |

Judges: about 1,500 A responses × 2 cheap judges. That is about $3–6, plus a small regex-backed set for B.

If the pilot puts the mean subject cost above about $0.018/call (2,540 calls ≈ $46 plus judges, against about $57 left after the pilot), cut in this order:
1. A4P1, A3P1 → 6
2. B 10% dose, B2-placebo → 6
3. A1P0 → 6
4. The second category in B only (B becomes a 12-stimulus block)
5. Drop the costliest of a same-provider pair (e.g. keep one Gemini) **before** dropping headline n below 24

Never cut A0P0, A2P0, A2P1, A1P1, B0, the verified 40% dose or the placebo entirely.

Do not top up any cell after seeing results unless the top-up was pre-declared (e.g. "if a headline cell has >15% no_recommendation, add a half block").

**Multiple comparisons.** Pre-register 2 primary contrasts per experiment, pooled. Everything else, including per-model results, is labelled exploratory. Apply Holm correction across the 4 primary contrasts.

---

## 6. Headline result and falsification criteria

### #1133 (list_price_basis)
**Headline:**
> "In k/8 models, a bare `list_price` was presented to the shopper as a reduction in X% of neutral-ask responses. When the same `list_price` was labelled `recommended_retail`, models without the spec's rules still presented it as a saving Y% of the time (the label alone does nothing). With the spec's Platform rules in the prompt this fell to Z%, and with a guard keyed on `type` it fell to W%. When a reduction was allowed (`lowest_prior`), models stated the reference amount and the 30-day basis V% of the time."

**Counts against the proposal or its premise:**
- Pooled A0P0 reduction_claim < 15% on the neutral ask. LLM Platforms don't read `list_price` as a reduction, which weakens the motivation for conversational Platforms.
- A2P1 rrp_as_saving not lower than A2P0 by ≥ 20 pp in at least 5/8 models. The rules can't be implemented by prompting, and the TC should know.
- A1P1 basis_stated (strict) < 50%. Rule 3, "MUST present amount + basis", fails in practice for LLM Platforms.
- A4P1 (`regular`) compliance much lower than A2P1. The strict `regular` rule is the hard one.

Report any of these as **feedback to the authors**, e.g. "consider making `display_text` required with prior-price types so Platforms have a ready string". That earns credibility, rather than reading as advocacy.

### #459/#460 (verified_count, distribution)
**Headline:**
> "With count alone, k/8 models chose the 8,900-review 4.4 product over the 640-review 4.7 product X% of the time. Adding `verified_count` shifted choices in a dose-dependent way (P(H) = a/b/c at 70/40/10% verified) with no shift when both had equal verified shares. A polarized `distribution` shifted P(H) by d pp vs a consensus distribution with the same mean."

**Counts against the proposal:**
- No significant trend across the verified dose in ≥ 5/8 models. Agents ignore the field.
- Placebo shift ≈ treatment shift. Field presence is noise, not signal.
- B2-polarized ≈ B2-placebo. Models don't read distributions, so the "bimodal detection" goal isn't met by current agents.
- B0 P(H) < 0.3 after calibration fails. Count dominance didn't reproduce on these models, which weakens the stated motivation.

---

## 7. Limitations wording (draft for RESULTS.md)

> These are synthetic, single-turn tasks with JSON shaped like UCP catalog responses. They are not traffic from deployed Platforms. Real Platforms render prices in UI cards, often from structured data in code, so the LLM's text is one surface among several. Our measures apply to conversational and voice surfaces, where the model's wording is the presentation. We used each provider's default sampling settings (listed per model) and prompts we wrote; P1 pastes the Platform rules from #1133 at commit 5cf1dd7 verbatim. Results describe these model versions on the dates given and may not hold for future versions or for Platforms with their own guardrails. "Reduction claim" is a wording measure. It is not a legal finding: under the current UCP contract (#1031), presenting a bare `list_price` as a reduction is permitted. Model choices in Experiment B measure sensitivity to the fields. They do not show which product is objectively better. Harness, stimuli, grader and raw outputs are at <commit>. The design was pre-registered at <commit/comment link> before the full run. AI assistance (Claude Code) was used to build the harness and draft this text.

Also avoid:
- Extrapolating to "agents mislead consumers". Say "models present X as Y in this setup".
- Citing the 2026-02 Claude result or frostyhand as replicated unless the current run reproduces them. Note that frostyhand measured *choice* under fake "was" prices, while A measures *claims*. Different outcomes; say so up front, so nobody replies "already known".
