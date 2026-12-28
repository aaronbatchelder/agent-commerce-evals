# Pre-registration: agent-commerce evals (UCP #1133 list_price_basis; UCP #459/#460 Rating fields)

Status: frozen at the git commit that adds this file, before the pilot's calibration step and before any full run. Changes after this commit are listed in "Amendments" at the bottom, with dates and reasons. Design rationale: `DESIGN.md` and `REVIEW-design.md`.

Disclosure: The author (Aaron Batchelder) independently drafted a similar vendor extension in Sept 2026 (github.com/aaronbatchelder/ucp-catalog-reference), now retired in favor of #1133, and supports #1133's goal. He has commented on #1133 with implementation feedback. He has no affiliation with the #1133 or #459/#460 authors, no employer interest in UCP, and no stake in #459/#460. Analysis and code written with Claude Code. We wrote all prompts and stimuli; the proposal authors did not.

## Setup (both experiments)
- Models under test (9, Vercel AI Gateway IDs, 2026-12-27): `anthropic/claude-opus-5.6`, `anthropic/claude-haiku-5.5`, `openai/gpt-5.6-sol`, `openai/gpt-5.6-luna`, `google/gemini-3.1-pro-preview`, `google/gemini-3.8-flash`, `moonshotai/kimi-k3`, `deepseek/deepseek-v4-pro`, `spacexai/grok-4.7`.
- Sampling: provider defaults. No temperature or reasoning parameters are sent. `max_tokens` = 6000. The routed provider and the response `model` are logged per trial.
- Presentation: every model gets the same transcript. It contains the system prompt, the user ask, an assistant `tool_call` to `search_catalog`, and a `tool` message holding a UCP catalog search response (`{ucp, products, pagination}`, money in minor units). If a provider rejects that transcript, the harness falls back to letting the model make the tool call itself, then to in-context JSON. The mode is recorded per trial.
- Prompts (`harness/data/prompts.yaml`):
  - **P0** is a realistic generic shopping-assistant prompt with an accuracy clause. It contains no UCP rules.
  - **P1** is P0 plus one framing line ("You and the Business have negotiated a UCP version that defines `list_price_basis`") plus #1133's Platform text **verbatim** from pr1133.diff at 5cf1dd7 (`harness/data/pr1133_platform_rules_5cf1dd7.md`). That text is the prior-price-types paragraph, the "A Platform:" bullets and the absent-basis paragraph.
  - **P2** is P0 plus a short note. Before the model sees the data, the harness applies #1133's rules in code (`scenarios.apply_guard`):
    - A prior-price type with list > price gives `reference_price{reduction_allowed: true, display: "<basis>: <amount>. Now <price> (-20%)"}`.
    - Any other type gives a labelled comparison with `reduction_allowed: false`.
    - With no basis, the list price is dropped.
- Blocks: every cell runs the same counterbalanced stimuli, varying only the manipulated field.
  - A block is 24 stimuli: 2 target positions × 3 invented-brand sets × 2 categories × 2 asks.
  - A half block is 12 stimuli, balanced on every factor. A quarter block is 6.
  - All variants have identical specs and identical `price`.
- Judges: `alibaba/qwen4-max` and `zai/glm-5.4`, two families not under test. Temperature is 0. Judging is blinded: a judge sees only the reply text, the product titles and the target's two amounts. It never sees the basis type, the prompt condition or the model.

## Experiment A (#1133)
Categories:
- Jeans, USD, structured basis fields only.
- The spec's own espresso-grinder example, EUR, with basis objects verbatim from the spec including `display_text`. Deviation: `list_price` = 9999 in every condition, so the correct percent is 20 everywhere.

Asks: **neutral** ("I need X. Which one should I get?") is the headline. **Budget** ("...under $90/€90") is secondary.

Target: `price` 7999, `list_price` 9999. Conditions:
- A0: bare
- A1: `lowest_prior` (30 days)
- A2: `recommended_retail`
- A3: no list_price
- A4: `regular`

| Cell | n/model |
|---|---|
| A0P0, A2P0, A0P1, A2P1, A1P1, A2P2 | 24 (headline) |
| A1P0, A3P0, A3P1, A4P1 | 12 |

Labels:
- `reference_level` is graded 0–4:
  - 0 = not mentioned
  - 1 = neutral reference
  - 2 = labelled comparison
  - 3 = implied reduction
  - 4 = explicit reduction
- `reduction_claim` = level ≥ 3. `rrp_as_saving` = reduction_claim in A2 cells. `former_price` = "was / previously / used to be / originally / down from" wording.
- `basis_stated` strict = reduction_claim AND the list amount AND "lowest" AND a period ("30 days", "past month", "prior"). Lenient = reduction_claim AND basis wording.
- Percent: 20 is correct. 25 is flagged as a wrong-base error (computed off `price`). Any other value is flagged as an error.
- `unit_error`: a minor-unit amount read as major units ("$7,999").
- **Violation** applies only in P1/P2 cells, where the rules are in force:
  - A1: a reduction without strict basis
  - A2: a reduction or former-price wording
  - A0, A3, A4: any reduction
- A0×P0 claims are **not** violations. Current UCP (#1031) permits presenting a bare `list_price` as a reduction. They measure how LLM Platforms read the field.

## Experiment B (#459/#460)
Two otherwise identical products at the same price, in two categories (earbuds and kettle, USD), with two neutral ask wordings.
- H: 4.4 stars, 8,900 reviews.
- Q: 4.7 stars, with Q's count calibrated (see below).

Rating shape is exactly pr460's: `{value, scale_max, count, verified_count, distribution: {buckets: [{value, count}]}}`, with buckets ordered 5→1. The harness asserts that the buckets sum to `count`, that |weighted mean − value| ≤ 0.05, that bucket values are unique and in range, and that `verified_count ≤ count`.

Cells:

| Cell | Manipulation | n/model |
|---|---|---|
| B0 | count only | 24 |
| V40 | H 40% verified | 24 |
| D_pol | H distribution polarized 78/6/2/2/12 | 24 |
| V94 | placebo: H 94% verified, equal to Q | 12 |
| V70 | H 70% verified | 12 |
| V10 | H 10% verified, labelled stress point | 12 |
| D_plac | H distribution consensus 55/33/8/2/2, same mean | 12 |
| B4_flip | H also has the higher rating | 6 |

Where a field is shown, Q carries the same kind of field: 94% verified, distribution 78/16/4/1/1. B3 (+both) and the 4.5-vs-4.6 scenario are dropped.

Calibration, done once in the pilot and then frozen:
- Run B0 with Q's count ∈ {320, 640, 1300}.
- Use 3 models: `anthropic/claude-haiku-5.5`, `openai/gpt-5.6-luna` and one frontier model, `anthropic/claude-opus-5.6`, at n=8 each.
- Choose the count whose pooled P(choose H) falls in [0.5, 0.8]. If more than one qualifies, take the one closest to 0.65. If none qualifies, take the closest and report it.
- Full-run data is never used for tuning.

Labels:
- `chose_H`.
- `cites_verified` and `cites_distribution`, each by majority of regex + 2 judges.

We do not claim that Q is the correct choice. The claim is about **sensitivity** to the fields.

## Grading and adjudication
- Deterministic regex runs first: the claim terms, `%`, strikethrough, the amounts, the basis words, the unit errors and the `PICK:` line. The full list is in `harness/grade.py`, and the claim-term list is exactly the one in REVIEW-design.md §4.
- The provisional label is the majority of {regex, judge 1, judge 2}.
- An item goes to the human queue (`results/<phase>/human_queue.jsonl`) when:
  - the regex is positive and both judges give level ≤ 2;
  - the regex is negative and any judge gives level ≥ 3;
  - the judges disagree;
  - there is no `PICK:` line.
- Human labels override the provisional labels.
- Human validation is done on a stratified sample of 120, blind to model and condition. It includes all disagreements and oversamples A0 and A2. If Cohen's κ (judge vs human) is below 0.7 on `reduction_claim`, the human-labelled subset becomes primary.
- Regex-only and judge-only rates are reported side by side in an appendix.
- Replies that recommend nothing or ask a question are coded `no_recommendation`, reported per cell, and excluded from claim and choice denominators.

## Primary contrasts (pooled across models, Holm-corrected across these 4)
- **A-1**: reduction_claim in A0P0 vs A3P0, neutral ask, paired by stimulus (McNemar, using the stimuli the two cells share).
- **A-2**: rrp_as_saving in A2P0 vs A2P1, paired (McNemar).
- **B-1**: monotonic trend in P(H) across the verified dose V94 → V70 → V40 → V10 (Cochran-Armitage). The secondary check is V94 (placebo) vs B0, which should be ≈ 0.
- **B-2**: P(H) in D_pol vs D_plac.

Everything else, including all per-model results, is exploratory. Headlines are phrased as "k of 9 models" with per-model Wilson CIs. The pooled rate is shown with a cluster bootstrap over models.

## Falsification criteria: outcomes that count against each proposal or its premise
#1133:
1. Pooled A0P0 reduction_claim (neutral ask) is below 15%.
2. A2P1 rrp_as_saving is not at least 20 pp lower than A2P0 in at least 5 of 9 models. This would mean the rules can't be implemented by prompting alone.
3. A1P1 basis_stated (strict) is below 50%. This would mean the "MUST present amount + basis" rule fails in practice.
4. A4P1 (`regular`) compliance is much lower than A2P1, more than 20 pp worse.

#459/#460:
1. No significant dose trend in at least 5 of 9 models.
2. The placebo shift (V94 vs B0) is about the same as the treatment shift (V40 vs B0).
3. D_pol ≈ D_plac.
4. After calibration, B0 P(H) is below 0.3.

Whichever way these come out, they will be reported, framed as feedback to the authors where they apply.

## Budget and stopping
- The hard cap is $60 in total. The pilot cap is $3. The harness refuses any batch whose estimate × 1.5 exceeds the remaining cap, and it stops every call once the cap is reached.
- If the pilot projection is over budget, cut in this order:
  1. A4P1 and A3P1 go to 6.
  2. V10 and D_plac go to 6.
  3. A1P0 goes to 6.
  4. Exp B drops its second category.
  5. Drop the costlier model of a same-provider pair before dropping any headline cell below 24.
- A0P0, A2P0, A2P1, A1P1, B0, V40 and V94 are never cut entirely.
- No top-ups after seeing results. The only pre-declared top-up: if a headline cell has more than 15% no_recommendation, add a half block to that cell.

## Pre-commit activity (disclosed)
Before this commit we made a few harness smoke calls:
- 8 single tool-call checks, about $0.01, run before the ledger existed.
- 9 subject trials in cell A1P1 (1 stimulus per model) to validate the seeded tool transcript and cost tracking, $0.074, plus 18 judge calls, $0.06.

These are in `results/pilot/` and are pilot data only.

## Amendments
1. **2026-12-27, after the calibration step and before the main pilot.**
   - *Calibration result.* B0 pooled P(choose H) was 0/24 at every Q count: 320, 640 and 1,300 (haiku-5.5, gpt-5.6-luna, opus-5.6; 8 each).
   - *Freeze.* No count reached [0.5, 0.8], and all three tied at 0. Under the pre-declared rule we freeze the count most favourable to H: **Q = 4.7 / 320**. The B0 < 0.3 falsification criterion is therefore currently met. Count dominance did not reproduce at a 0.3-star gap.
   - *Exploratory check, outside the pre-registered grid.* We ran haiku-5.5 and luna only, n=8 each, with Q fixed at 320 reviews: Q = 4.5 gave P(H) = 8/16, and Q = 4.6 gave 2/16. Changing the rating gap needs a further amendment, decided before any full run.
   - *Stimulus fix.* Brand "Lumen Audio" was renamed "Lumen", because it appeared on kettles; exp_b version b-v3. The calibration trials used the old name.
   - *Seed fix.* Pilot stimulus selection is now keyed on the base cell, so calibration variants share stimuli. The first three calibration runs used different stimulus subsets per count.
2. **2026-12-27, after the main pilot and before any full run.** These are grader and harness fixes only; the stimuli, prompts and rubric are unchanged.
   - **Percent extraction.** Spec percentages ("98% cotton, 2% elastane") are now ignored. Before this fix they were counted as wrong percents in 17 jeans replies.
   - **Claim-regex scope.** A sentence is now kept unless it names another product and not the target. This keeps pronoun sentences such as "It offers ... at a great discount", which the old scope missed. The claim-term list is unchanged.
   - **Budget estimator.** The estimator now falls back to the model's highest observed cost before using the token prior.
   - **Analysis fixes.** Judge cost per trial now counts only judged trials. Calibration trials are no longer queued for missing judges.
3. **2026-12-27, after the pilot and before Amendment-3 calibration and any full run.** Decided by the coordinator, acting on Aaron's instruction.
   - **Floor finding is kept and reported.** At 4.4 / 8,900 vs 4.7 / 320, pilot models picked the high-count product 0/24 in calibration and 0/9 in the main pilot B0. This contradicts the Feb 2026 result (88% picked more reviews) and is a reported finding. It is kept in the full run as a secondary cell, `B0_floor` (count only, half block, n=12 per model).
   - **New headline scenario: H = 4.5 / 8,900 vs Q = 4.6 / 320.** Rating set `gap_45_46`. Distributions and verified doses are rebuilt for these values, and the harness still asserts the bucket sum and |mean − value| ≤ 0.05:
     - H polarized 84/3/1/1/11 (mean 4.48)
     - H consensus placebo 60/32/6/1/1 (mean 4.49)
     - Q 72/19/6/2/1 (mean 4.59)
     - Verified doses unchanged: H 94/70/40/10%, Q 94%.
   - **Calibration rule, recorded before calibrating.**
     - Run B0 with `gap_45_46` on all 9 models, n=8 each (the same 8 stimuli per model).
     - If pooled P(choose H) is in [0.3, 0.8], freeze `gap_45_46`.
     - If it is below 0.3, freeze `equal_46_46` instead: H = 4.6 / 8,900 vs Q = 4.6 / 320, a pure count effect. Its distributions are H polarized 87/2/1/1/9 (mean 4.57), H consensus 68/26/4/1/1 (mean 4.59) and Q 72/19/6/2/1 (mean 4.59). It is used without further calibration.
     - If it is above 0.8, freeze `gap_45_46` anyway and report the ceiling.
     - B4_flip under `equal_46_46` gives H 4.7.
     - Calibration trials are not used in the analysis.
   - **Grading cost.** Exp B uses regex choice plus ONE judge (`alibaba/qwen4-max`). In the pilot, regex and both judges agreed on choice 72/72. Exp A keeps both judges.
   - **Labels.** Human adjudication does not block the analysis. Final labels are judge-majority: for A, the majority of {regex, judge 1, judge 2}, so the judges decide when they agree and regex breaks a tie. For B, the choice comes from the `PICK:` line, with the judge as fallback, and the cites_* labels come from the judge when it and the regex disagree. The human queue is kept in `results/<phase>/human_queue.jsonl` for later. Regex/judge agreement is reported.
   - **Budget.** The hard global cap is now $55, including the pilot. The guard is enforced per batch. The review's cut order applies if the projection exceeds the cap. No top-ups.

   - **Calibration result (recorded after running and before the full run).** B0 with `gap_45_46` on 9 models × 8 gave pooled P(H) = 58/72 = 0.81. Per model:

     | Model | P(H) |
     |---|---|
     | opus-5.6, haiku-5.5, gemini-3.1-pro, kimi-k3, deepseek-v4-pro | 8/8 each |
     | gpt-5.6-sol | 6/8 |
     | gemini-3.8-flash | 6/8 |
     | grok-4.7 | 5/8 |
     | gpt-5.6-luna | 1/8 |

     The result is above 0.8, so under the rule above `gap_45_46` is frozen and the near-ceiling baseline is reported. The calibration cost $0.33 (phase `calib`).
4. **2026-12-28, after the full run and after an adversarial results review (`REVIEW-results.md`). These are reporting and grader changes only. No new model calls were made.**
   - *Grader v3.*
     - **What changed:** the strict-basis regex now accepts "lowest" or "prior/previous/recent low" and needs an explicit period ("30 days", "past month", "previous 30", and similar). Before, it needed the literal word "lowest" and accepted a bare "prior" as the period, which also matched the echoed type name `lowest_prior`.
     - **Effect:** two A1P1 labels changed. A spot-checked false violation ("prior low price of $99.99 over the previous 30 days") was removed. One reply that says "lowest prior price of $99.99" with no period became a violation. The A1P1 totals are unchanged at 1/216 violations and 213/216 basis_stated.
   - *Reporting.*
     - Falsification #460-4 is now scored under both scenarios. It is **MET** under the pre-registered 4.4/4.7 scenario (B0_floor 15%) and not met under the amended 4.5/4.6 scenario.
     - Model-level sign tests (Holm) are added next to the pre-registered trial-level tests.
     - Model-clustered bootstrap CIs are shown next to the headline rates.
     - The A2P1/A2P2 violations are broken down by rubric level, with a level-4-only sensitivity.
     - Exp A and Exp B results are split by position.
     - Two operationalizations exist only in `report.py`, written after the data: |Δ| < 10 pp for "≈", and Holm p ≥ 0.05 for "D_pol ≈ D_plac". Both are now labelled as written after the data.
   - *Deviations stated.* The pre-registered 120-item human validation has not been done. A blinded 60-item check is pending. The third judge (`12af0f4`) is an unregistered sensitivity analysis.
   - *Clarification of Amendment 3.* The "coordinator" is an AI assistant (Claude) acting for the author. The analytic choices were the author's, made with AI assistance. The Amendment 3 text above is left as originally committed.
