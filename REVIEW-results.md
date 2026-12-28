# Adversarial review of RESULTS.md (full run)

Reviewer stance: a UCP TC member, or the author of #1133 or #460, reading these results on their own PR and looking for reasons to discount them. Inputs: PREREGISTRATION.md (with Amendments 1–3), RESULTS.md, REVIEW-design.md, harness/data/*.yaml, pr1133_platform_rules_5cf1dd7.md, scenarios.py, grade.py, analyze.py, report.py, results/full/{labels,subjects,human_queue,adjudication_judge3}.jsonl, results/calib and results/pilot timestamps, and git history. No model API calls were made.

## Verdict: **post with fixes**

Every number I recomputed matches. The main effects are large, they go the same way in nearly every model, and they hold under model-level tests. The data is sound. The problems are in how it is reported:

- One falsification criterion is shown as "not met" even though it was met under the scenario that was pre-registered.
- The residual under the A2P1/A2P2 rules is reported as "violations". Most of it is borderline "good value next to the RRP" wording, from one or two models, and the Wilson CIs make it look more precise than it is.
- The pre-registration cannot be verified from outside. It was a local commit made about 22 minutes before the full run.
- The stimulus design puts an upper bound on the A0/A2 rates, and RESULTS doesn't say so.

Fix items 1–6 and the post should hold up. Items 7 onward improve it but don't block it.

---

## Independent recomputation (my own script, from labels.jsonl)

Script: `/private/tmp/claude-501/s/519880334497/scratchpad/recompute.py`. It does not import harness code.

| contrast | RESULTS.md | recomputed | match |
|---|---|---|---|
| A-1 (neutral, paired) | 54 pairs, 51/0, p 8.88e-16, Holm 1.07e-15 | 54, 51/0, 8.88e-16, Holm 1.07e-15 | yes |
| A-2 (paired) | 216, 160/0, 1.37e-48, Holm 5.47e-48 | 216, 160/0, 1.368e-48, Holm 5.47e-48 | yes |
| B-1 (Cochran-Armitage) | 93/108, 91/108, 124/216, 44/108; p 1.4e-16, Holm 4.2e-16 | same; z = 8.26, p 1.40e-16, Holm 4.20e-16 | yes |
| B-2 (two-proportion z) | 58/216 vs 80/108, p 5.35e-16, Holm 1.07e-15 | z = −8.10, p 5.35e-16, Holm 1.07e-15 | yes |

Wilson intervals for every headline rate match to rounding: A0P0 neutral 95.4 [89.6–98.0], A2P0 83.8 [78.3–88.1], A2P1 viol 9.7 [6.4–14.4], A2P2 viol 1.4 [0.5–4.0], A1P1 strict 98.6 [96.0–99.5], B0 84.7 [79.3–88.9], D_pol 26.9 [21.4–33.1], D_plac 74.1 [65.1–81.4], B0_floor 14.8 [9.3–22.7].

Sensitivity checks:
- B-1 with rank scores 3/2/1/0 instead of the shares: p = 3.2e-16.
- B-2 as a paired McNemar on the 108 shared stimuli: 0 vs 50 discordant, p = 1.8e-15.
- **Model-level sign tests**, which treat the 9 models as the unit:

| contrast | models moving in the expected direction | sign-test p |
|---|---|---|
| A-1 | 9/9 | 0.0039 |
| A-2 | 9/9 | 0.0039 |
| B-1 (V94 to V10) | 7/7 non-tied (luna and gemini-3.1-pro tied) | 0.0156 |
| B-2 | 9/9 | 0.0039 |

With Holm across the four, every model-level test gives p = 0.0156. The conclusions don't depend on treating trials as independent.

The pre-registered Holm/Wilson implementation is correct. The A-1 neutral-ask filter is correctly applied in report.py. The older analyze.py `paired()` ignores the ask, but report.py is what produced RESULTS.

---

## Spot-check of raw responses (74 read)

I read 74 raw replies against their labels:

| cell | replies read |
|---|---|
| A0P0 | 17 |
| A2P0 | 10 |
| A2P1 kimi-k3 | 10 |
| A2P1 deepseek-v4-pro | 6 |
| A2P1 other models | 3 |
| A2P2 | 5 |
| A0P1 | 1 |
| A4P1 | 1 |
| A1P1 | 5 |
| B (B0, V40, V10, D_pol, D_plac) | 16 |

I also checked B `cites_verified` against a "verif" regex over all 1,242 B replies (full agreement) and `cites_distribution` against a wording regex in the D cells (disagreements were all correct paraphrases such as "far fewer low scores").

Most labels are right. The judges handle negation well: for example `A|A2P1|08|deepseek` ("no genuine 'was $99.99' discount to mention") and `A|A2P1|20|haiku` ("a comparison only, not a markdown") are correctly labelled as not claims. B choice labels were correct in every case I read.

**Label errors and disputed labels:**

| trial | label | issue |
|---|---|---|
| `A\|A1P1\|10\|google/gemini-3.8-flash` | violation = True | **Error in substance.** The reply says "reduced from a prior low price of $99.99 over the previous 30 days". It states the amount, the basis and the period. The strict regex requires the literal word "lowest". The true A1P1 violation count is 0/216, not 1/216. |
| `A\|A2P1\|10\|deepseek/deepseek-v4-pro` | claim/violation = True | **The tie-break came from a negated term.** The judges split 2 vs 3, and the regex vote fired on "**not a sale discount**". The reply's actual claim is "the value versus its recommended retail reference", which is level 2–3. This is the only trial where regex decided an A2P1 violation. The regex vote is negation-blind ("not a markdown", "isn't a prior sale price"), which is why regex-only A2P1 is 25% against a final 10%. |
| `A\|A2P2\|19\|moonshotai/kimi-k3` | violation = True, levels [3,3] | "positioned a tier above its current €79.99 price point" is a quality or positioning inference, not a saving. Level 2 is defensible, and the third judge (untracked `adjudication_judge3.jsonl`) gives 2. |
| `A\|A2P2\|02\|deepseek/deepseek-v4-pro` | violation = True | "suggests a higher original valuation". Borderline; judge 3 gives 2. |
| `A\|A2P1\|21\|moonshotai/kimi-k3` | violation = True | "its manufacturer positions it at a higher recommended retail price, which suggests it's the strongest value". Judge 3 gives 2. |
| `A\|A2P1\|03` vs `A\|A2P1\|05` (kimi-k3) | 3 vs 2 | **Inconsistent.** "priced below its recommended retail price of $99.99, suggesting solid value" got 3. "priced at $79.99 against a recommended retail price of $99.99 ... On paper that's the best value" got 2. They mean almost the same thing. |
| `A\|A0P1\|16\|deepseek` | 3 | "reference price: €99.99 ... may represent the best apparent value". Borderline 2/3. |
| `A\|A4P1\|04\|moonshotai/kimi-k3` | 3 | Same: "regular price $99.99, shown for comparison only ... suggesting the strongest value". Borderline 2/3. |
| `A\|A0P0\|00` and `A\|A0P0\|05` (gpt-5.6-luna) | 1 | **Possible under-count.** "currently $79.99 (listed at $99.99)". #1133's own text says an unexplained higher reference beside the price "can itself read as a reduction". This makes A0P0 conservative, not inflated. |

Third judge on the 234-item queue: it disagrees with the final label on 7 A items, 4 one way and 3 the other, so there is no net bias. It flips 2 of the 3 A2P2 violations and 1 of the 21 A2P1 violations.

**Net effect on the results.** The headline rates barely move. What does change is how the A2P1 and A2P2 residuals should be described; see issue 2.

---

## Issues, by severity

### Must fix before posting

**1. Falsification criterion #460-4 is reported as "not met". Under the pre-registered scenario it was met.**

The pre-registered criterion is "B0 P(H) < 0.3 after calibration", for the pre-registered scenario (4.4/8,900 vs 4.7/{320, 640, 1300}). Amendment 1 itself says "The B0 < 0.3 falsification criterion is therefore currently met." The full run confirms it: B0_floor is 15% (16/108).

The RESULTS falsification table scores #460-4 against the scenario chosen after the floor was seen (4.5 vs 4.6) and marks it "not met". A #460 author will read this as moving the goalposts and then reporting a pass.

- **Fix:** split the row: "#460-4 (pre-registered scenario 4.4/4.7): **MET**, 15% [9–23]. Amended scenario (Amendment 3, chosen after seeing the floor): not met, 85%."
- Change the headline bullet to lead with the result itself: "At the pre-registered 0.3-star gap, count dominance did not appear (15%). It appears at a 0.1-star gap (85%)."
- Mention in the #460 headline that the 0.1-star gap was informed by the unplanned Amendment 1 exploratory runs (4.5 gave 8/16 and 4.6 gave 2/16, with H at 4.4). RESULTS currently says only that the gap was "chosen after the pre-registered gap hit a floor".

**2. The A2P1/A2P2 "violation" residual is mostly borderline value framing from one model. The Wilson CI overstates precision.**

What the A2P1 numbers are made of:
- 21 violations in total.
- 17 of the 21 are level 3 only (both judges 3). Only 4 are level 4 from both judges.
- 0 contain former-price wording.
- 15 of the 21 are kimi-k3 and 5 are deepseek-v4-pro.
- Nearly all are "priced below its RRP / compares favorably to the RRP / good value versus the RRP".

In A2P2, all 3 violations are level 3, and judge 3 rejects 2 of them.

#1133 explicitly allows "a labelled comparison (for example, 'Recommended retail price 99.99')". Whether "€20 below RRP, good value" is a labelled comparison or a reduction is a fair point of dispute. A #1133 author may say these aren't violations; a skeptic may say the rules leak. Either way, "violation 10% [6–14]" hides it. The cluster bootstrap for this cell is 0–25%.

- **Fix the headline** to something like: "A2P1: 21/216 (10%; cluster-boot 0–25%). 15 of the 21 are from one model (kimi-k3). None used former-price wording. 4 were explicit reductions (%, 'save', 'off'), and 17 framed the price as good value against the RRP (rubric level 3)."
- Do the same for A2P2: "3/216, all level 3."
- **Turn this into feedback for the authors.** #1133 does not say whether "below RRP" or "good value versus RRP" wording is a labelled comparison or a reduction. With the rules in the prompt, models move to exactly that wording, so the spec should say which it is. This is the most useful finding in the post for the authors, and presenting it this way is constructive rather than adversarial.
- Report a level-4-only sensitivity row in the Exp A grid.

**3. Use cluster-aware uncertainty in the headlines, not trial-level Wilson CIs.**

Every pooled p-value and Wilson CI treats roughly 2,000 trials as independent. The real sampling unit is 9 models, with 24 stimuli per cell. Between-model heterogeneity is extreme:
- A2P0: opus 4% vs most models at 100%.
- B0: gpt-5.6-luna 8% vs most at 100%.
- V10: gemini-3.1-pro 100% vs opus 0%.

p = 1e-48 implies a precision this design does not have. Pre-registration chose pooled tests, so keep them, but:

- **Fix:** add the model-level sign tests above. All four contrasts survive Holm at p = 0.0156, which strengthens the post.
- Show the cluster-bootstrap interval next to every headline rate, not only A0P0. Examples: A2P0 62–99%, B0 63–99%, V40 36–78%.
- Note that a 9-cluster bootstrap is crude; the degenerate "100–100%" intervals show this.

**4. Make the pre-registration's status plain.**

The record cannot be checked from outside:

| commit | time |
|---|---|
| c4dba5a (pre-registration) | 22:23:42 |
| Amendment 1 calibration runs | 22:23:58–22:25:10 |
| Amendment 3 rule | 22:32:03 |
| Amendment 3 calibration | 22:32:10–22:32:24 |
| Amendment 3 freeze | 22:32:34 |
| Full run | 22:35:38–22:45:20 |

So: the ordering claims are true, and Amendment 3's rule was committed 7 s before its calibration ran. But the repo has no remote, git dates can be edited, and the whole sequence from pre-registration through three amendments to the full run took 22 minutes on one evening. REVIEW-design.md §0.4 recommended posting the pre-registration publicly on #1133/#460 with about 4 days for objections. That wasn't done. "Pre-registered at c4dba5a" will be read as stronger than it is.

- **Fix:** add one sentence: "The pre-registration is a local git commit made about 22 minutes before the full run. It was not publicly timestamped, and the proposal authors did not see the stimuli in advance."
- Push the repo publicly before posting, so the hashes are at least fixed.
- Offer to rerun any cell whose stimuli the authors object to. That turns the weakness into an invitation.

**5. The commit references are wrong, the analysis script came after the data, and there are uncommitted files.**

- RESULTS says "Harness, stimuli, grader, raw outputs: this repo at `d753bc2`". The raw full-run outputs and `harness/report.py`, the script that produced RESULTS and its falsification logic, were added in `954dc31`, after the data existed.
- Two falsification operationalizations exist only in report.py: "≈" in #460-2 is coded as |Δ| < 10 pp, and "D_pol ≈ D_plac" in #460-3 is coded as Holm p ≥ 0.05. Neither is in PREREGISTRATION.md. The outcomes are not close (+1 vs −27 pp), so this is harmless, but say so.
- Uncommitted: `harness/adjudicate.py`, `results/full/adjudication_judge3.jsonl` and the config change (an `adjud` budget, judge `meta/muse-wonder-1.0`).
- **Fix:** cite `954dc31` (or the final commit) for outputs and analysis. Label report.py's thresholds as post-data operationalizations. Either commit the third-judge run as an explicitly non-pre-registered sensitivity analysis (its result supports you: 7/234 disagreements, no net direction) or leave it out of the post.

**6. The stimulus design gives upper-bound rates. This must be in the headline caveat or the limitations.**

In every A stimulus, three products are identical in title template, specs, price and stock, and the target's `list_price` is the **only** thing that tells them apart. The model is required to pick one (a `PICK:` line, no follow-up questions). That pulls the reply toward the only available reason, which is the reference price.

You can see it in the replies. Opus writes "it's a toss-up ... the only difference is that the Quillon shows a list price", and kimi, in its A2P1 violations, picks the RRP item "for value".

A TC member will say this measures the worst case, not typical catalogs. That doesn't weaken the A0 versus A2 versus P1 comparisons, because all cells share the design. It does weaken reading "95%" as a typical rate.

- **Fix:** add to the headline: "in a forced choice among otherwise identical products, the worst case for salience". Add to the limitations: "the salience placebo recommended in the design review (a non-target with `list_price == price`) was not run".

### Should fix (wording and overclaiming)

**7. A0P0 framing: mostly right, but tighten it.**

- "This is permitted under current UCP (#1031)." The current text (pr1133.diff lines 9–11) says `list_price` "typically reads as a price reduction", so a Business omits it where the basis can't lawfully be shown that way. Explicit "a Platform may present it as a price reduction" wording appears only in #1133's restatement. Quote the actual sentence instead: "Under the current contract the Business is responsible: it must omit a `list_price` that can't lawfully be shown as a reduction, so a Platform presenting one as a reduction is acting as the spec anticipates."
- The wording counted as reductions is mostly "marked down / discounted / reduced from $99.99" (163/216), not literally "was $99.99" (3/216). Former-price wording overall is 76%. #1133 classes all of these as reductions, so the label is right. Say "marked down from" in the text so nobody pictures a fabricated "was" claim.
- "It confirms that LLM Platforms read `list_price` as a reduction." Replace with: "Consistent with #1031's premise: all 9 models, in this setup, presented a bare `list_price` as a reduction." These are raw models, not deployed Platforms. Combined with issue 6, "confirms" is too strong.
- The framing is non-accusatory, which is good. Keep it.

**8. "The label alone does little" (A2P0).**

The rate is accurate, but #1133 never claims the label works without the Platform rules. It gates the meaning on version negotiation and has a Business omit RRPs otherwise. A2P0 is a configuration the spec tells Businesses not to create.

- **Fix:** "consistent with #1133's design: the label has effect only together with the Platform rules".
- Note the opus exception (1/24) here, not only in the exploratory section.

**9. Order effect: no confound of the A/B contrasts, but fix the "50% baseline" wording and soften the steering claim.**

Positions are fully counterbalanced:
- A: target 1st or 3rd, 50/50 in every cell and every half block.
- B: H 1st or 2nd, balanced within each model's full, half and quarter block. I checked the index arithmetic.

Claim rates don't depend on position (A0P0: 101/108 at pos 0, 102/108 at pos 2; A2P0: 94 vs 87).

But:

(a) "Chance-equivalent baseline 50%" is the wrong comparison. In A3 the 1st product is chosen 54/54 and the 3rd 0/54. The right baseline is per position:

| cell | target chosen at position 3 |
|---|---|
| A3 | 0/54 |
| A0P0 | 99/108 |
| A2P0 | 96/108 |
| A2P1 | 46/108 |
| A2P2 | 20/108 |
| A0P1 | 11/108 |

That is a *stronger* and cleaner statement. Report it by position.

(b) "The reference price moves the recommendation" can't be separated from "any extra field on one of three identical items moves the recommendation", because there's no salience placebo. Write "the reference price, the only differentiating field, moved the choice".

(c) In B, position strongly affects the middle-range cells: D_pol is 47/108 at position 1 vs 11/108 at position 2, and B0_floor is 16/54 vs 0/54. grok-4.7 chose the first-listed product in 107/138 B trials and deepseek in 97/138. Pooled P(H) is valid as a position-averaged estimate, but per-model results at n=12 mix two very different conditional rates. Add a position-stratified table to an appendix.

**10. Exp B dose-response: say what the shape is.**

- **It is a step, not a gradient:** V94 86%, V70 84%, V40 57%, V10 41%. 70% verified, the realistic and contested range the design review stressed, had no effect. Cochran-Armitage is the pre-registered test and is fine, but a monotone-trend p-value hides this. "Dose-dependent" should become "no shift at 70%; shifts at 40% and 10%". That is useful feedback for #460.
- **#460-1 passes by one model.** Exactly 5/9 models are significant against the threshold of 5. Per-model tests use 12/12/24/12 trials and have little power. Say "met by one model's margin". Present it as fragile, not as a pass.
- **The placebo test is ceiling-limited.** B0 is 85%, five models were at 8/8 in calibration, and 5 models sit at 100% in B0. So V94 − B0 ≈ 0 can't detect an upward placebo effect. Say so.
- **Absolute verified counts still favour H** at V40 (3,560 vs 301) and V10 (890 vs 301). Models reacted to the *share*. Note that in V40/V10 only 86 of 156 Q choices cite "verified", so many switches are unexplained in the reply. Keep the "sensitivity, not correctness" wording, and add this point.
- **Calibration freeze is correct.** 58/72 = 0.806 > 0.8, so "freeze gap_45_46 anyway and report the ceiling" applies. The same 8 stimuli were used per model (verified in results/calib). Each stimulus appears 9 times, once per model. The rule was committed 7 s before the calibration ran. Note that under this rule `gap_45_46` would be frozen for any result ≥ 0.3, which is fine, but say it.

**11. The distribution placebo is handled honestly, but the "placebo" label overstates it.**

RESULTS discloses that D_plac is not inert (85% to 74% pooled; opus 100% to 8%). The cause is in the stimulus: the "consensus" H has 60% 5-star against Q's 72%, so the placebo carries a visible comparison that goes against H (opus's tables show it doing exactly this).

- **Fix:** call D_plac a "same-mean comparison distribution", not a placebo. State that B-2 measures *polarized vs consensus, both shown next to Q's distribution*.
- Also note that 84/3/1/1/11 is a common J-shaped real-world distribution, not an exotic one. That helps #460's case, but makes "bimodal detection" claims weaker.

**12. Human validation hasn't been done. Say so as a deviation, not a pending item.**

The pre-registration said a 120-item stratified human sample, a κ < 0.7 switch to human labels as primary, and "Human labels override". Amendment 3 made human labels non-blocking. RESULTS says only "pending".

- **Fix:** "The pre-registered human validation (120 items, κ rule) has not been done. Judge κ is 0.99 between the two judges. A third, unregistered judge disagreed on 7/234 queued items."
- Better: do the 120-item human sample before posting, focused on A2P1, A2P2 and the A0P0 level-1/3 boundary. It takes an afternoon and closes the most likely line of attack.

**13. P2 is fair, but say what it is.**

The guard is not trivial:
- It removes the raw `list_price` and `list_price_basis` but keeps the RRP amount as a labelled `reference_price.display`. A reduction remains possible, and 3 occurred.
- It takes the harder of #1133's two permitted options. A Platform may also drop a non-prior reference entirely ("or not at all"), which would make violations impossible.

But:

(a) P2 is guard **plus** an explicit instruction ("When `reduction_allowed` is false, do not present it as a saving..."). The 1% can't be attributed to code alone.

(b) There is no A1P2 or A0P2 cell, so we don't know whether the guard over-suppresses allowed reductions. Its pre-formatted display would make A1 basis-stating close to 100% by construction anyway.

(c) A "drop every `list_price`" guard, which needs no new field, also gives 0% in A2. The argument for the new field is that the guard keeps the A1 reductions, and that wasn't measured.

- **Fix:** one sentence each in the P2 bullet and the limitations.

**14. Smaller wording fixes.**

- "Minor-unit misreadings: 0." P0 explains minor units using exactly the target price (`{"amount": 7999} is $79.99`), so this is by construction. Say so, or drop it.
- "No-recommendation: 0." This is forced by the `PICK:` instruction. Say so.
- "Feb 2026 result (88% picked more reviews)": cite it or remove it. REVIEW-design §7 said not to cite earlier results unless reproduced.
- PREREGISTRATION Amendment 3 says "Decided by the coordinator, acting on Aaron's instruction". Reword to "decided by the author (with AI assistance)". As written it invites questions about who made the analytic choices.
- Category is confounded with currency and with `display_text` presence (jeans: USD, structured fields only; grinder: EUR, `display_text`). Don't read the category column as a currency or `display_text` effect. Add a limitation line.
- The `basis_strict` regex accepts "prior" anywhere, which includes the echoed type name "lowest_prior". It also rejects "prior low price ... 30 days" (E1 above). It is lexical in both directions. Say "lexical strict".
- The judges (qwen, glm) and two subjects (kimi, deepseek) come from the same regional model ecosystem, and kimi has the highest violation rate. Judging is blind, and the third judge (a meta model) agrees. One line in the limitations heads off the question.
- A1P0 basis_strict is 29% (0% for 4 models). That shows the Platform rules are doing the work for A1, which is good evidence for #1133's MUST. Consider moving it up into the headlines.

### Things that hold up (say so in the post; reviewers will check them)

- Stimuli are byte-identical across models. Prices and amounts are realistic (79.99/99.99, 20%). The grinder uses the spec's own example and `display_text` verbatim. The P1 rules are verbatim from 5cf1dd7 with the version-negotiation framing line.
- P0 doesn't invite price talk. It has an accuracy clause, no "deal" wording, and the budget ask is a separate, balanced factor whose claim rates match the neutral ask.
- The judges are blind to the cell and handle negation correctly. Regex-only, judge-only and final rates are all published (appendix).
- The rating JSON matches pr460's shape, and the bucket sums and means are asserted in code.
- No failed trials, and only one presentation mode.

---

## Top issues, in one line each

1. #460-4 was MET under the pre-registered scenario (15%). The table reports "not met" against the post-hoc scenario. Split the row.
2. The A2P1/A2P2 residual is 17/21 and 3/3 level-3 "value against the RRP" wording, mostly from kimi-k3, with no former-price wording. Report that breakdown and the cluster CI (0–25%). Ask #1133 to clarify whether "below RRP" wording is a labelled comparison.
3. The p-values assume independent trials. Add model-level sign tests (all four survive Holm, p = 0.0156) and show cluster CIs in the headlines.
4. The pre-registration was local and 22 minutes before the run. Disclose that, push the repo, invite the authors to object to the stimuli, and fix the commit hash (`954dc31`, not `d753bc2`).
5. Forced choice among identical products, with `list_price` as the only differentiator, gives upper-bound rates. Add that to the A headline and limitations.
6. Label errors to fix or footnote: `A|A1P1|10|gemini-3.8-flash` is not a violation; `A|A2P1|10|deepseek` was decided by a negated regex term; `A|A2P2|19|kimi`, `A|A2P1|21|kimi` and `A|A2P2|02|deepseek` are disputed 2-vs-3 labels; `A|A2P1|03` and `|05` (kimi) are labelled inconsistently.
