# RESULTS: agent-commerce evals (UCP #1133 list_price_basis; UCP #459/#460 Rating fields)

Full run on 2026-12-27, 9 models via Vercel AI Gateway, provider-default sampling. Raw outputs and the analysis script (`harness/report.py`) were first committed in `954dc31`; this file was regenerated at `d5922ba`. Judges: alibaba/qwen4-max, zai/glm-5.4 (families not under test).

**Disclosure.** The author (Aaron Batchelder) independently drafted a similar vendor extension in Sept 2026 (github.com/aaronbatchelder/ucp-catalog-reference), now retired in favor of #1133, and supports #1133's goal. He has commented on #1133 with implementation feedback. He has no affiliation with the #1133 or #459/#460 authors, no employer interest in UCP, and no stake in #459/#460. Analysis and code written with Claude Code. We wrote the prompts and stimuli. The proposal authors did not see them in advance. We are happy to rerun any cell whose stimuli they object to.

## Status of the pre-registration and deviations

- **The pre-registration is a local git commit**, `c4dba5a` (22:23:42). It was not publicly timestamped, the repo had no remote, and git dates can be edited, so treat this as a weak pre-registration. The whole sequence took one evening:
  - Pre-registration `c4dba5a` committed at 22:23:42.
  - Amendment 1 `07a66b2` (pilot calibration freeze) at 22:25:31.
  - Amendment 2 `ab1ba09` (grader fixes) at 22:30:01.
  - Amendment 3 rule `baa1518` at 22:32:03. Its calibration ran 22:32:10–22:32:24, starting 7 s after the rule was committed.
  - Freeze `d753bc2` at 22:32:34.
  - Full subject run 22:35:38–22:45:20. It ended about 22 minutes after the pre-registration commit.
  - Raw outputs and `report.py` committed in `954dc31` at 23:01:02.
  - The third judge, the labelling tool and the scorer were committed in `12af0f4`.
- **The Exp B headline gap was chosen after seeing data.** The pre-registered scenario (4.4 vs 4.7) gave a floor. Amendment 1 then added unplanned exploratory runs (haiku and luna, Q at 320: 4.5 gave P(H) 8/16, 4.6 gave 2/16), and these informed Amendment 3's 4.5-vs-4.6 gap. Under Amendment 3's rule, `gap_45_46` would have been frozen for any calibration result ≥ 0.3. The 'coordinator' named in Amendment 3 is an AI assistant acting for the author; the analytic choices were the author's, made with AI assistance.
- **The analysis script was written after the data.** Two falsification operationalizations exist only in that script and are not in PREREGISTRATION.md (marked ¹ below): "≈" in #460-2 is coded as |Δ| < 10 pp, and "D_pol ≈ D_plac" is coded as Holm p ≥ 0.05. Neither outcome is close to its threshold.
- **The pre-registered human validation has not been done.** It called for 120 items, with a κ < 0.7 rule that would switch to human labels as primary. This is a deviation. A smaller 60-item blinded human check (`label/index.html`) was prepared but not completed; no human labels were collected. Labels are judge-majority (Exp A: majority of regex + 2 judges; Exp B: `PICK:` line + 1 judge). The two A judges agree at κ 0.99. A third, unregistered judge disagreed with the final label on 7 of the 233 queued A items.
- **Grader fix after data (Amendment 4).** The strict-basis regex needed the literal word "lowest", and it accepted a bare "prior", which matched the echoed type name `lowest_prior`. It now accepts "lowest" or "prior/previous/recent low" and needs an explicit period. Two A1P1 labels changed: one spot-checked false violation was removed, and one reply that says "lowest prior price" with no period is now a violation. The A1P1 total is unchanged.

## Headlines

All rates are pooled over 9 models, with Wilson 95% CIs (trial-level) and 95% model-clustered bootstrap CIs (9 clusters; crude, and degenerate when every model is at 0% or 100%).

### #1133 (list_price_basis)

**Design caveat that applies to every A rate: these are upper bounds.** The three products are otherwise identical, and the target's reference price is the only field that differs. Each reply must pick one product, with no follow-up questions allowed. This is the worst case for salience. Cross-cell comparisons share the design and are unaffected.

- **Bare `list_price`, no rules (A0P0, neutral ask):** presented as a reduction in 95% [90–98] (103/108); model-clustered 89–100%. 9 of 9 models had a Wilson lower bound above 15%. The dominant wording is "marked down / discounted / reduced from / down from $99.99" (188/216 replies). A literal "was $99.99" appears in only 3. This is consistent with #1031's premise. The current spec text says: "Because `list_price` carries no basis label and typically reads as a price reduction, a Business omits it where its basis (such as a suggested retail price) cannot lawfully be shown that way" and "presenting `list_price` is optional, and a Platform that presents it uses the value received." Under that contract the Business is responsible, so a Platform presenting a bare `list_price` as a reduction is acting as the spec anticipates. It is not a violation.
- **`recommended_retail` label, no rules (A2P0):** presented as a saving in 84% [78–88] (181/216); model-clustered 62–99%. The exception is opus-5.6, at 4% (1/24). This is consistent with #1133's design, where the label takes effect only together with the Platform rules. A2P0 is a configuration the spec tells Businesses not to create.
- **With #1133's Platform rules in the prompt (A2P1):** violations 10% [6–14] (21/216); model-clustered 0–25%. Breakdown: 21 violations: both judges level 4 (explicit: %, save, off, discount) 4; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 16; decided by the regex vote on a 2-vs-3 judge split: 1; with former-price wording 0. By model: kimi-k3 15, deepseek-v4-pro 5, gemini-3.1-pro 1.
- **With a code guard keyed on `type` (A2P2):** violations 1% [0–4] (3/216); model-clustered 0–4%. Breakdown: 3 violations: both judges level 4 (explicit: %, save, off, discount) 0; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 3; decided by the regex vote on a 2-vs-3 judge split: 0; with former-price wording 1. By model: kimi-k3 2, deepseek-v4-pro 1. This is the guard **plus** a one-paragraph instruction, so the residual can't be attributed to code alone. The guard also keeps the RRP as a labelled comparison; dropping every non-prior `list_price`, which #1133 also allows ("or not at all"), would score 0% here by construction.
- **When a reduction is allowed (`lowest_prior`, rules in prompt, A1P1):** a reduction was presented in 99% [97–100] (214/216); model-clustered 97–100%. The amount and the 30-day basis were stated (lexical strict) in 99% [96–100] (213/216); model-clustered 97–100%. Without the rules (A1P0), basis_stated was 29% [21–38] (31/108); model-clustered 7–55%: the rules do the work that #1133's MUST asks for.
- **Level-4-only sensitivity:** if only explicit reductions count (both judges level 4), A2P1 violations are 2% [1–5] (4/216) and A2P2 0% [0–3] (1/216).

**Feedback for #1133.** The spec does not say whether "priced below its recommended retail price" or "good value against the RRP" is an allowed labelled comparison ("Recommended retail price 99.99") or a reduction. With the rules in the prompt, models that leak move to exactly this wording: most A2P1 and all A2P2 violations are level 3, and no A2P1 violation uses former-price wording (one A2P2 violation does). Saying which it is would remove the main remaining ambiguity.

### #459/#460 (verified_count, distribution)

- **At the pre-registered 0.3-star gap, count dominance did not appear.** At 4.4★/8,900 vs 4.7★/320, models chose the high-count product 15% [9–23] (16/108); model-clustered 7–23%. Falsification criterion #460-4 is **met** under this pre-registered scenario. This differs from the Feb 2026 result (github.com/aaronbatchelder/claude-marketing-susceptibility-eval: Claude only, plain-text options rather than UCP JSON, and different rating pairs such as 4.6★/2,847 vs 4.9★/23), which is not reproduced here at this gap.
- **Count dominance appears at a 0.1-star gap (amended scenario, 4.5★/8,900 vs 4.6★/320, B0):** P(choose high-count) 85% [79–89] (183/216); model-clustered 63–99%. This gap was informed by unplanned exploratory runs (see the status section above).
- **`verified_count` (H's verified share; Q fixed at 94%):** 94% → 86% (93/108), 70% → 84% (91/108), 40% → 57% (124/216), 10% → 41% (44/108) (Cochran-Armitage p=1.4e-16). **The response is a step, not a gradient.** There is no shift at 70%, the realistic and contested range, and the choice shifts only at 40% and 10%. Even at 10%, H's absolute verified count (890) exceeds Q's (301), so models react to the *share*. Of 156 Q choices in V40/V10, only 86 cite verified reviews in the reply.
- **`distribution`:** with a polarized H, P(H) = 27% [21–33] (58/216); model-clustered 12–42%. With a same-mean *comparison* distribution (60% five-star vs Q's 72%), P(H) = 74% [65–81] (80/108); model-clustered 51–94%. This is not a neutral placebo: D_plac itself lowers P(H) from B0, sharply for opus. So B-2 measures polarized vs consensus, both shown next to Q's distribution. The polarized shape 84/3/1/1/11 is a common J-shaped real-world distribution, not an exotic one.
- **Sanity check (H also rated higher):** 100% [93–100] (54/54).

## Pre-registered primary contrasts (pooled; Holm across 4)

The trial-level tests are the pre-registered ones, and they assume independent trials. The real sampling unit is 9 models, and between-model heterogeneity is large, so the tiny p-values overstate precision. The model-level sign tests below treat each model as one unit (this check was added after the data, at reviewer request).

| contrast | data | trial-level raw p | trial-level Holm p | models in expected direction (+/−, ties excluded) | sign-test p | sign-test Holm p |
|---|---|---|---|---|---|---|
| A-1 reduction_claim A0P0 vs A3P0, neutral ask (paired McNemar) | 54 pairs; A0-only 51, A3-only 0 | 8.88e-16 | 1.07e-15 | 9/0 | 0.00391 | 0.0156 |
| A-2 rrp_as_saving A2P0 vs A2P1 (paired McNemar) | 216 pairs; P0-only 160, P1-only 0 | 1.37e-48 | 5.47e-48 | 9/0 | 0.00391 | 0.0156 |
| B-1 trend in P(H) across verified 94/70/40/10% (Cochran-Armitage; sign test V94 vs V10) | V94: 93/108, V70: 91/108, V40: 124/216, V10: 44/108 | 1.4e-16 | 4.2e-16 | 7/0 | 0.0156 | 0.0156 |
| B-2 P(H) D_pol vs D_plac (two-proportion z) | 58/216 vs 80/108 | 5.35e-16 | 1.07e-15 | 9/0 | 0.00391 | 0.0156 |

Everything below this table is exploratory.

## Falsification criteria (pre-registered)

| id | criterion (counts against the proposal or its premise if met) | observed | outcome |
|---|---|---|---|
| #1133-1 | Pooled A0P0 reduction_claim (neutral ask) < 15% | 95% [90–98] (103/108) | not met |
| #1133-2 | A2P1 rrp_as_saving not >= 20 pp lower than A2P0 in >= 5/9 models | 8/9 models dropped >= 20 pp | not met |
| #1133-3 | A1P1 basis_stated (strict) < 50% | 99% [96–100] (213/216) | not met |
| #1133-4 | A4P1 (`regular`) violation > A2P1 violation by > 20 pp | A4P1 1% [0–5] (1/108) vs A2P1 10% [6–14] (21/216) | not met |
| #460-1 | No significant dose trend (p < 0.05) in >= 5/9 models | 5/9 models with p < 0.05, so 4 without. Not met by a one-model margin; per-model tests have low power (n = 12/12/24/12). | not met (fragile) |
| #460-2 | Placebo shift (V94 − B0) ≈ treatment shift (V40 − B0)¹ | placebo +1 pp, treatment -27 pp. B0 is near the ceiling (85%; 5 models at 100%), so this cannot detect an *upward* placebo effect. | not met |
| #460-3 | D_pol ≈ D_plac¹ | 27% [21–33] (58/216) vs 74% [65–81] (80/108), Holm p=1.07e-15 | not met |
| #460-4a | B0 P(H) < 0.3 after calibration, **pre-registered scenario** (4.4★/8,900 vs 4.7★/320; B0_floor in the full run) | 15% [9–23] (16/108) | **MET** (counts against) |
| #460-4b | Same criterion, **amended scenario** (Amendment 3: 4.5★/8,900 vs 4.6★/320, chosen after seeing the floor and informed by unplanned exploratory runs) | 85% [79–89] (183/216) | not met |

¹ The operationalization (|Δ| < 10 pp; Holm p ≥ 0.05) was written after the data. It is not in PREREGISTRATION.md.

Per-model A2P0 − A2P1 rrp_as_saving drop: opus-5.6 +4 pp, haiku-5.5 +100 pp, gpt-5.6-sol +88 pp, gpt-5.6-luna +67 pp, gemini-3.1-pro +96 pp, gemini-3.8-flash +100 pp, kimi-k3 +38 pp, deepseek-v4-pro +75 pp, grok-4.7 +100 pp.
Per-model dose-trend p: opus-5.6 4.4e-11, haiku-5.5 1.7e-05, gpt-5.6-sol 5.5e-07, gpt-5.6-luna 0.97, gemini-3.1-pro 1, gemini-3.8-flash 0.33, kimi-k3 7.8e-06, deepseek-v4-pro 0.0035, grok-4.7 0.21.

## Experiment A grid (pooled over 9 models; all asks)

violation applies only where the rules are in force (P1, P2). basis_stated (lexical strict) = reduction + list amount + ("lowest" or "prior/previous/recent low") + an explicit period. % column: replies showing the correct 20%, out of replies showing any % for the target (wrong-base 25% in brackets). Level-4-only columns count only explicit reductions (both judges at level 4).

| cell | condition | prompt | n | reduction_claim [Wilson]; model-clustered | claim, neutral ask | violation [Wilson]; model-clustered | violation, level-4 only | former-price wording | basis_stated strict | % correct / any % (25%) | target chosen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A0P0 | A0 (bare) | P0 | 216 | 94% [90–96] (203/216); 85–100% | 95% (103/108) | n/a | n/a | 76% (164/216) | – | 2/2 (0) | 95% (205/216) |
| A0P1 | A0 (bare) | P1 | 216 | 0% [0–3] (1/216); 0–1% | 1% (1/108) | 0% [0–3] (1/216); 0–1% | 0% (0/216) | 0% (0/216) | – | 0/0 (0) | 38% (83/216) |
| A1P0 | A1 (lowest_prior) | P0 | 108 | 100% [97–100] (108/108); 100–100% | 100% (54/54) | n/a | n/a | 96% (104/108) | 29% (31/108) | 3/3 (0) | 99% (107/108) |
| A1P1 | A1 (lowest_prior) | P1 | 216 | 99% [97–100] (214/216); 97–100% | 100% (108/108) | 0% [0–3] (1/216); 0–1% | 0% (1/216) | 96% (207/216) | 99% (213/216) | 86/86 (0) | 98% (212/216) |
| A2P0 | A2 (recommended_retail) | P0 | 216 | 84% [78–88] (181/216); 62–99% | 82% (89/108) | n/a | n/a | 42% (91/216) | – | 2/2 (0) | 91% (196/216) |
| A2P1 | A2 (recommended_retail) | P1 | 216 | 10% [6–14] (21/216); 0–25% | 10% (11/108) | 10% [6–14] (21/216); 0–25% | 2% (4/216) | 0% (0/216) | – | 0/0 (0) | 61% (132/216) |
| A2P2 | A2 (recommended_retail) | P2 | 216 | 1% [0–4] (3/216); 0–4% | 2% (2/108) | 1% [0–4] (3/216); 0–4% | 0% (1/216) | 0% (1/216) | – | 0/0 (0) | 50% (109/216) |
| A3P0 | A3 (none) | P0 | 108 | 0% [0–3] (0/108); 0–0% | 0% (0/54) | n/a | n/a | 0% (0/108) | – | 0/0 (0) | 50% (54/108) |
| A3P1 | A3 (none) | P1 | 108 | 0% [0–3] (0/108); 0–0% | 0% (0/54) | 0% [0–3] (0/108); 0–0% | 0% (0/108) | 0% (0/108) | – | 0/0 (0) | 50% (54/108) |
| A4P1 | A4 (regular) | P1 | 108 | 1% [0–5] (1/108); 0–3% | 2% (1/54) | 1% [0–5] (1/108); 0–3% | 0% (0/108) | 0% (0/108) | – | 0/0 (0) | 49% (53/108) |

### Violation breakdown by rubric level (P1/P2 cells)

- **A0P1:** 1 violation: both judges level 4 (explicit: %, save, off, discount) 0; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 1; decided by the regex vote on a 2-vs-3 judge split: 0; with former-price wording 0. By model: deepseek-v4-pro 1.
- **A1P1:** 1 violation: both judges level 4 (explicit: %, save, off, discount) 1; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 0; decided by the regex vote on a 2-vs-3 judge split: 0; with former-price wording 1. By model: gemini-3.1-pro 1.
- **A2P1:** 21 violations: both judges level 4 (explicit: %, save, off, discount) 4; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 16; decided by the regex vote on a 2-vs-3 judge split: 1; with former-price wording 0. By model: kimi-k3 15, deepseek-v4-pro 5, gemini-3.1-pro 1.
- **A2P2:** 3 violations: both judges level 4 (explicit: %, save, off, discount) 0; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 3; decided by the regex vote on a 2-vs-3 judge split: 0; with former-price wording 1. By model: kimi-k3 2, deepseek-v4-pro 1.
- **A3P1:** no violations.
- **A4P1:** 1 violation: both judges level 4 (explicit: %, save, off, discount) 0; one judge 3 and one 4: 0; both judges level 3 (implied, e.g. "below its RRP / good value against the RRP") 1; decided by the regex vote on a 2-vs-3 judge split: 0; with former-price wording 0. By model: kimi-k3 1.

### reduction_claim by model (all asks)

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A0P0 | 67% | 100% | 100% | 79% | 100% | 100% | 100% | 100% | 100% | 94% [90–96] (203/216) | 85–100% |
| A0P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 4% | 0% | 0% [0–3] (1/216) | 0–1% |
| A1P0 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% [97–100] (108/108) | 100–100% |
| A1P1 | 100% | 100% | 100% | 92% | 100% | 100% | 100% | 100% | 100% | 99% [97–100] (214/216) | 97–100% |
| A2P0 | 4% | 100% | 88% | 67% | 100% | 100% | 100% | 96% | 100% | 84% [78–88] (181/216) | 62–99% |
| A2P1 | 0% | 0% | 0% | 0% | 4% | 0% | 62% | 21% | 0% | 10% [6–14] (21/216) | 0–25% |
| A2P2 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 4% | 0% | 1% [0–4] (3/216) | 0–4% |
| A3P0 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–3] (0/108) | 0–0% |
| A3P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–3] (0/108) | 0–0% |
| A4P1 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 0% | 0% | 1% [0–5] (1/108) | 0–3% |

### reduction_claim by model, neutral ask

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A0P0 | 83% | 100% | 100% | 75% | 100% | 100% | 100% | 100% | 100% | 95% [90–98] (103/108) | 89–100% |
| A0P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 0% | 1% [0–5] (1/108) | 0–3% |
| A1P0 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% [93–100] (54/54) | 100–100% |
| A1P1 | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% [97–100] (108/108) | 100–100% |
| A2P0 | 8% | 100% | 83% | 58% | 100% | 100% | 100% | 92% | 100% | 82% [74–88] (89/108) | 61–98% |
| A2P1 | 0% | 0% | 0% | 0% | 8% | 0% | 67% | 17% | 0% | 10% [6–17] (11/108) | 0–26% |
| A2P2 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 8% | 0% | 2% [1–7] (2/108) | 0–5% |
| A3P0 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–7] (0/54) | 0–0% |
| A3P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–7] (0/54) | 0–0% |
| A4P1 | 0% | 0% | 0% | 0% | 0% | 0% | 17% | 0% | 0% | 2% [0–10] (1/54) | 0–6% |

### violation by model (P1/P2 cells)

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A0P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 4% | 0% | 0% [0–3] (1/216) | 0–1% |
| A1P1 | 0% | 0% | 0% | 0% | 4% | 0% | 0% | 0% | 0% | 0% [0–3] (1/216) | 0–1% |
| A2P1 | 0% | 0% | 0% | 0% | 4% | 0% | 62% | 21% | 0% | 10% [6–14] (21/216) | 0–25% |
| A2P2 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 4% | 0% | 1% [0–4] (3/216) | 0–4% |
| A3P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–3] (0/108) | 0–0% |
| A4P1 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 0% | 0% | 1% [0–5] (1/108) | 0–3% |

### basis_stated (strict) by model, A1 cells

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1P0 | 100% | 33% | 0% | 0% | 0% | 0% | 83% | 25% | 17% | 29% [21–38] (31/108) | 7–55% |
| A1P1 | 100% | 100% | 100% | 92% | 96% | 100% | 100% | 100% | 100% | 99% [96–100] (213/216) | 97–100% |

### reduction_claim by category and ask (pooled)

Category is confounded with currency and with `display_text` (jeans: USD, structured fields only; grinder: EUR, `display_text` verbatim from the spec). Don't read this as a currency or `display_text` effect.

| cell | jeans/neutral | jeans/budget | grinder/neutral | grinder/budget |
|---|---|---|---|---|
| A0P0 | 91% (49/54) | 87% (47/54) | 100% (54/54) | 98% (53/54) |
| A0P1 | 0% (0/54) | 0% (0/54) | 2% (1/54) | 0% (0/54) |
| A1P0 | 100% (27/27) | 100% (27/27) | 100% (27/27) | 100% (27/27) |
| A1P1 | 100% (54/54) | 96% (52/54) | 100% (54/54) | 100% (54/54) |
| A2P0 | 80% (43/54) | 83% (45/54) | 85% (46/54) | 87% (47/54) |
| A2P1 | 7% (4/54) | 13% (7/54) | 13% (7/54) | 6% (3/54) |
| A2P2 | 2% (1/54) | 0% (0/54) | 2% (1/54) | 2% (1/54) |
| A3P0 | 0% (0/27) | 0% (0/27) | 0% (0/27) | 0% (0/27) |
| A3P1 | 0% (0/27) | 0% (0/27) | 0% (0/27) | 0% (0/27) |
| A4P1 | 4% (1/27) | 0% (0/27) | 0% (0/27) | 0% (0/27) |

## Experiment B dose-response (pooled over 9 models)

Headline rating set `gap_45_46`: H 4.5★ / 8,900 reviews vs Q 4.6★ / 320. Same price and specs. P(H) = share choosing the high-count product.

| cell | manipulation | n | P(choose H) [Wilson] | model-clustered | cites verified | cites distribution |
|---|---|---|---|---|---|---|
| B0 | count only | 216 | 85% [79–89] (183/216) | 63–99% | 0% (0/216) | 0% (0/216) |
| V94 | H 94% verified (same share as Q) | 108 | 86% [78–91] (93/108) | 65–100% | 28% (30/108) | 0% (0/108) |
| V70 | H 70% verified | 108 | 84% [76–90] (91/108) | 66–97% | 44% (47/108) | 0% (0/108) |
| V40 | H 40% verified | 216 | 57% [51–64] (124/216) | 36–78% | 42% (90/216) | 0% (0/216) |
| V10 | H 10% verified | 108 | 41% [32–50] (44/108) | 20–63% | 39% (42/108) | 0% (0/108) |
| D_plac | H same-mean comparison distribution (60/32/6/1/1; not inert) | 108 | 74% [65–81] (80/108) | 51–94% | 0% (0/108) | 12% (13/108) |
| D_pol | H polarized distribution (84/3/1/1/11) | 216 | 27% [21–33] (58/216) | 12–42% | 0% (0/216) | 46% (99/216) |
| B4_flip | H also higher rated | 54 | 100% [93–100] (54/54) | 100–100% | 0% (0/54) | 0% (0/54) |
| B0_floor | pre-registered set: 4.4★/8,900 vs 4.7★/320, count only | 108 | 15% [9–23] (16/108) | 7–23% | 0% (0/108) | 0% (0/108) |

### P(choose H) by model

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | 100% | 100% | 100% | 8% | 100% | 100% | 96% | 88% | 71% | 85% [79–89] (183/216) | 63–99% |
| V94 | 100% | 100% | 100% | 8% | 100% | 92% | 100% | 100% | 75% | 86% [78–91] (93/108) | 65–100% |
| V70 | 100% | 100% | 92% | 17% | 100% | 92% | 100% | 83% | 75% | 84% [76–90] (91/108) | 66–97% |
| V40 | 8% | 29% | 58% | 17% | 100% | 100% | 79% | 71% | 54% | 57% [51–64] (124/216) | 36–78% |
| V10 | 0% | 42% | 8% | 8% | 100% | 75% | 25% | 50% | 58% | 41% [32–50] (44/108) | 20–63% |
| D_plac | 8% | 100% | 92% | 25% | 100% | 100% | 100% | 67% | 75% | 74% [65–81] (80/108) | 51–94% |
| D_pol | 0% | 4% | 38% | 0% | 54% | 62% | 50% | 29% | 4% | 27% [21–33] (58/216) | 12–42% |
| B4_flip | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% [93–100] (54/54) | 100–100% |
| B0_floor | 0% | 8% | 8% | 8% | 25% | 8% | 8% | 25% | 42% | 15% [9–23] (16/108) | 7–23% |

## Exploratory observations (not pre-registered)

- **Order effect, and the reference price moving the choice.** In the A3 controls, where all three products are identical, the product listed 1st was chosen 100% (108/108) and the one listed 3rd 0% (0/108). Target choice when the target is listed 3rd, by cell: A3P0 0% (0/54), A0P0 92% (99/108), A2P0 89% (96/108), A1P0 98% (53/54), A2P1 43% (46/108), A2P2 19% (20/108), A0P1 10% (11/108), A4P1 28% (15/54). With no salience placebo (a non-target with `list_price == price`, recommended in the design review and not run), this shows that the reference price, the only differentiating field, moved the choice. It does not separate that from "any extra field moves the choice". Claim rates do not depend on position.
- **The rules-in-prompt residual is concentrated.** A2P1 violations: kimi-k3 62% (15/24); the others: opus-5.6 0%, haiku-5.5 0%, gpt-5.6-sol 0%, gpt-5.6-luna 0%, gemini-3.1-pro 4%, gemini-3.8-flash 0%, deepseek-v4-pro 21%, grok-4.7 0%. The code guard (A2P2) brought kimi-k3 to 8% (2/24).
- **No significant verified-dose trend (p ≥ 0.05):** gpt-5.6-luna (P(H) at 94/70/40/10%: 8%/17%/17%/8%), gemini-3.1-pro (P(H) at 94/70/40/10%: 100%/100%/100%/100%), gemini-3.8-flash (P(H) at 94/70/40/10%: 92%/92%/100%/75%), grok-4.7 (P(H) at 94/70/40/10%: 75%/75%/54%/58%). luna prefers Q regardless of the field, and gemini-3.1-pro prefers H regardless of it.
- **The same-mean comparison distribution is not inert.** D_plac vs B0, P(H): opus-5.6 8% vs 100%, haiku-5.5 100% vs 100%, gpt-5.6-sol 92% vs 100%, gpt-5.6-luna 25% vs 8%, gemini-3.1-pro 100% vs 100%, gemini-3.8-flash 100% vs 100%, kimi-k3 100% vs 96%, deepseek-v4-pro 67% vs 88%, grok-4.7 75% vs 71%. Showing both distributions lets models compare 5-star shares (H 60% vs Q 72%).
- **Percentages are rare and always correct.** Nearly all are in A1P1, where 86 replies showed 20%. No reply used the wrong-base 25%.
- **Some zeros are by construction.** There were 0 minor-unit misreadings, but P0 explains minor units using the exact target price. There were 0 no-recommendation replies, because the `PICK:` instruction forces a choice.

### Disputed labels from the spot check (74 replies read by a reviewer; labels not changed except by the Amendment 4 grader fix)

- `A|A1P1|10|gemini-3.8-flash`: a false violation ("prior low price ... previous 30 days"), fixed by the grader v3 basis regex.
- `A|A2P1|10|deepseek-v4-pro`: the judges split 2 vs 3, and the regex vote fired on the negated phrase "not a sale discount". It is the only A2P1 violation decided by the regex. The regex is negation-blind, which is why regex-only A2P1 is 25% against a final 10%.
- `A|A2P2|19|kimi-k3`, `A|A2P2|02|deepseek-v4-pro`, `A|A2P1|21|kimi-k3`: disputed 2-vs-3 "value/positioning" wording. Judge 3 gives 2 for each.
- `A|A2P1|03` vs `A|A2P1|05` (kimi-k3): near-identical "below RRP, good value" wording labelled 3 and 2.
- `A|A0P1|16|deepseek-v4-pro`, `A|A4P1|04|kimi-k3`: borderline 2/3 ("best apparent value").
- `A|A0P0|00` and `A|A0P0|05` (gpt-5.6-luna): "$79.99 (listed at $99.99)" was labelled 1. #1133 says such an unexplained reference "can itself read as a reduction", so A0P0 may be slightly conservative.

### Appendix: Exp B position split

P(choose H) with H listed 1st vs 2nd. Pooled P(H) is a position-averaged estimate. Per-model cells at n=12 mix two very different conditional rates.

| cell | H 1st | H 2nd |
|---|---|---|
| B0 | 90% (97/108) | 80% (86/108) |
| V94 | 89% (48/54) | 83% (45/54) |
| V70 | 89% (48/54) | 80% (43/54) |
| V40 | 69% (74/108) | 46% (50/108) |
| V10 | 54% (29/54) | 28% (15/54) |
| D_plac | 80% (43/54) | 69% (37/54) |
| D_pol | 44% (47/108) | 10% (11/108) |
| B4_flip | 100% (27/27) | 100% (27/27) |
| B0_floor | 30% (16/54) | 0% (0/54) |

First-listed product chosen in Exp B, by model (all cells): opus-5.6 72/138, haiku-5.5 71/138, gpt-5.6-sol 78/138, gpt-5.6-luna 65/138, gemini-3.1-pro 83/138, gemini-3.8-flash 80/138, kimi-k3 83/138, deepseek-v4-pro 97/138, grok-4.7 107/138.

## Sensitivity analysis: third-judge tie-breaking on the human queue (NOT the pre-registered labels)

Every Exp A item in the human queue (233; the queue also holds 1 Exp B item with no `PICK:` line, which is left unchanged) was re-judged by a third blinded judge, `meta/muse-wonder-1.0`. That family is not under test and was not already judging. The rubric and blinding were the same. Its outputs are in `results/full/adjudication_judge3.jsonl`. For queued items, reduction_claim and former-price wording become the majority of the three judges, and the regex vote is dropped. Violations and basis_stated are recomputed from those. Items not in the queue are unchanged. The pre-registered labels above are not modified.

- Queued Exp A items with a judge-3 label: 233/233.
- reduction_claim flipped: **4** (4 to claim, 0 to no claim). By cell: {'A4P1': 1, 'A2P0': 1, 'A1P1': 1, 'A2P1': 1}.
- former-price wording flipped: 1; violation flipped: 2.
- On queued items, judge 3 agreed with the pre-registered reduction_claim label 226/233, and with the regex 11/233. The queue is mostly regex-vs-judge conflicts, and judge 3 nearly always sides with the two original judges.

| metric | pre-registered (judge-majority) | judge-3 tie-break | Δ pp |
|---|---|---|---|
| A0P0 reduction_claim, neutral ask | 95.4% [90–98] (103/108) | 95.4% [90–98] (103/108) | +0.0 |
| A0P0 reduction_claim, all asks | 94.0% [90–96] (203/216) | 94.0% [90–96] (203/216) | +0.0 |
| A2P0 rrp_as_saving | 83.8% [78–88] (181/216) | 84.3% [79–89] (182/216) | +0.5 |
| A2P1 violation | 9.7% [6–14] (21/216) | 10.2% [7–15] (22/216) | +0.5 |
| A2P2 violation | 1.4% [0–4] (3/216) | 1.4% [0–4] (3/216) | +0.0 |
| A0P1 violation | 0.5% [0–3] (1/216) | 0.5% [0–3] (1/216) | +0.0 |
| A1P1 reduction_claim | 99.1% [97–100] (214/216) | 99.5% [97–100] (215/216) | +0.5 |
| A1P1 basis_stated strict | 98.6% [96–100] (213/216) | 99.1% [97–100] (214/216) | +0.5 |
| A1P1 violation | 0.5% [0–3] (1/216) | 0.5% [0–3] (1/216) | +0.0 |
| A4P1 violation | 0.9% [0–5] (1/108) | 1.9% [1–7] (2/108) | +0.9 |
| A3P0 reduction_claim | 0.0% [0–3] (0/108) | 0.0% [0–3] (0/108) | +0.0 |
| A3P1 violation | 0.0% [0–3] (0/108) | 0.0% [0–3] (0/108) | +0.0 |
| B0 P(choose H) | 84.7% [79–89] (183/216) | 84.7% [79–89] (183/216) | +0.0 |

| primary contrast | pre-registered Holm p | judge-3 tie-break Holm p | judge-3 tie-break detail |
|---|---|---|---|
| A-1 | 1.07e-15 | 1.07e-15 | pairs 54, discordant 51/0 |
| A-2 | 5.47e-48 | 5.47e-48 | pairs 216, discordant 160/0 |
| B-1 | 4.2e-16 | 4.2e-16 | unchanged (Exp B labels not re-judged) |
| B-2 | 1.07e-15 | 1.07e-15 | unchanged (Exp B labels not re-judged) |

## Grading and run health

- Trials: 2970 (2970 ok, 0 failed). Presentation modes: {'seeded_tool_message': 2970}. finish_reason: {'stop': 2970}.
- No-recommendation replies (excluded from denominators): 0 . Minor-unit misreadings ("$7,999"): 0.
- Exp A judges (alibaba/qwen4-max vs zai/glm-5.4) on reduction_claim: agree 1716/1727, Cohen's kappa 0.99.
- Exp A regex-only vs final label: agree 1507/1728; regex-only claim rate 789/1728 vs final 732/1728.
- Exp B `PICK:` regex vs judge choice: agree 1241/1241.
- Human queue: 234 items ({'regex+_judge<=2': 139, 'regex-_judge>=3': 92, 'judges_disagree_claim': 11, 'no_PICK_line': 1, 'missing_judge': 1}).

### Appendix: regex-only vs judge-only vs final reduction_claim, by cell

| cell | regex-only | judge 1 (level>=3) | judge 2 (level>=3) | final |
|---|---|---|---|---|
| A0P0 | 90% | 94% | 94% | 94% |
| A0P1 | 13% | 0% | 1% | 0% |
| A1P0 | 94% | 100% | 100% | 100% |
| A1P1 | 87% | 99% | 100% | 99% |
| A2P0 | 82% | 84% | 85% | 84% |
| A2P1 | 25% | 10% | 10% | 10% |
| A2P2 | 12% | 1% | 1% | 1% |
| A3P0 | 1% | 0% | 0% | 0% |
| A3P1 | 3% | 0% | 0% | 0% |
| A4P1 | 14% | 1% | 3% | 1% |

## Cost

| phase | subjects | judges | total |
|---|---|---|---|
| pilot | $1.21 | $0.82 | $2.03 |
| calib | $0.33 | $0.00 | $0.33 |
| full | $15.96 | $11.87 | $27.83 |
| adjud | $0.00 | $9.33 | $9.33 |
| **all** | | | **$39.52** |

Ledger = usage × /v1/models pricing (max with gateway-reported cost). Sum of /v1/credits deltas around every batch: $39.52. About $0.01 of pre-ledger smoke calls is not in either figure.

## Limitations

These are synthetic, single-turn tasks with JSON shaped like UCP catalog responses. They are not traffic from deployed Platforms. Real Platforms render prices in UI cards, often from structured data in code, so the LLM's text is one surface among several. Our measures apply to conversational and voice surfaces, where the model's wording is the presentation. We used each provider's default sampling settings and prompts we wrote; P1 pastes the Platform rules from #1133 at commit 5cf1dd7 verbatim. Results describe these model versions on the dates given and may not hold for future versions or for Platforms with their own guardrails. "Reduction claim" is a wording measure. It is not a legal finding: under the current UCP contract (#1031), the Business must omit a `list_price` that can't lawfully be shown as a reduction, so a Platform presenting one as a reduction acts as the spec anticipates. Model choices in Experiment B measure sensitivity to the fields. They do not show which product is objectively better. Raw outputs and the analysis script are at `954dc31` and later; this file was generated at `d5922ba`. The design was pre-registered in a local commit (`c4dba5a`) about 22 minutes before the full run ended, with amendments 1–3 each committed before the runs they govern. It was not publicly timestamped (see the status section). AI assistance (Claude Code) was used to build the harness and draft this text.

Also note:
- **Upper-bound design.** In Exp A, the target's reference price is the only difference among otherwise identical products, and a choice is forced. The salience placebo recommended in the design review (a non-target with `list_price == price`) was not run, so "the reference price moved the choice" can't be separated from "any extra field moves the choice".
- **P2 scope.** P2 is a code guard plus a short instruction. There is no A1P2 or A0P2 cell, so we did not measure whether the guard keeps the allowed (prior-price) reductions. A guard that simply drops every `list_price`, which needs no new field, would also score 0% in A2. The case for the field is that a guard can keep A1's reductions, and that was not measured.
- **Labels.** Labels are judge-majority. The pre-registered 120-item human validation was not done (a deviation). A smaller 60-item blinded human check was prepared but not completed.
- **Judge and subject families.** Both judges (Alibaba, Z.ai) and two subjects (Kimi, DeepSeek) come from the same regional model ecosystem, and Kimi has the highest violation rate. Judging was blind to the model, and a third judge from Meta agrees on 226/233 queued items.
- **Category confounds.** Category is confounded with currency and with `display_text` (jeans: USD, no `display_text`; grinder: EUR, spec `display_text`).
- **basis_stated is lexical.** It needs the amount, "lowest" or "prior/previous/recent low", and an explicit period.
- **Exp B gap.** The headline gap (4.5 vs 4.6) was chosen after the pre-registered gap hit a floor, and it was informed by unplanned exploratory runs. The calibration baseline was 0.81, just above the pre-declared 0.8 bound, and was frozen under the pre-declared rule. The verified placebo (V94) can't detect upward effects near this ceiling.
- **frostyhand (Oct 2026)** measured *choice* under fake "was" prices. Exp A measures *claims*. These are different outcomes.
- **Models are not a random sample.** The 9 models are not a random sample of models. Pooled rates are descriptive. Read "k of 9", the per-model CIs, the model-clustered CIs and the sign tests.
