# RESULTS: agent-commerce evals (UCP #1133 list_price_basis; UCP #459/#460 Rating fields)

Full run, 2026-12-27/28. Harness, stimuli, grader, raw outputs: this repo at `954dc31`. Pre-registration: `PREREGISTRATION.md` (commit `c4dba5a`, amendments 1–3 committed before the runs they govern). 9 models via Vercel AI Gateway, provider-default sampling. Judges: alibaba/qwen4-max, zai/glm-5.4 (families not under test).

**Disclosure.** The author (Aaron Batchelder) independently drafted a similar vendor extension in Sept 2026 (github.com/aaronbatchelder/ucp-catalog-reference), now retired in favor of #1133, and supports #1133's goal. He has commented on #1133 with implementation feedback. He has no affiliation with the #1133 or #459/#460 authors, no employer interest in UCP, and no stake in #459/#460. Analysis and code written with Claude Code. We wrote the prompts and stimuli; the proposal authors did not review them.

Labels are judge-majority (Exp A: majority of regex + 2 judges; Exp B: `PICK:` line + 1 judge). Human adjudication is pending: 234 items are queued in `results/full/human_queue.jsonl`.

## Headlines

### #1133 (list_price_basis)

- **Bare `list_price`, no rules (A0P0, neutral ask):** presented as a reduction in 95% [90–98] (103/108) of replies (cluster-boot 89–100%); **9 of 9 models** had a Wilson lower bound above 15%. This is permitted under current UCP (#1031) and is not a violation. It confirms that LLM Platforms read `list_price` as a reduction.
- **`recommended_retail` label, no rules (A2P0):** still presented as a saving in 84% [78–88] (181/216) of replies. The label alone does little.
- **With #1133's Platform rules in the prompt (A2P1):** violation (reduction or former-price wording) 10% [6–14] (21/216).
- **With a code guard keyed on `type` (A2P2):** violation 1% [0–4] (3/216).
- **When a reduction is allowed (`lowest_prior`, rules in prompt, A1P1):** reduction presented 99% [97–100] (214/216); amount + 30-day basis stated (strict) 99% [96–100] (213/216).

### #459/#460 (verified_count, distribution)

- **Floor finding (0.3-star gap; secondary, reported per Amendment 3):** at 4.4★/8,900 vs 4.7★/320, models chose the high-count product 15% [9–23] (16/108). This does not reproduce the Feb 2026 "more reviews wins" result at that gap.
- **Headline scenario (4.5★/8,900 vs 4.6★/320), count only (B0):** P(choose high-count) 85% [79–89] (183/216); 8 of 9 models had a Wilson lower bound above 50%.
- **`verified_count` dose (H verified share; Q fixed at 94%):** 94% → 86% (93/108), 70% → 84% (91/108), 40% → 57% (124/216), 10% → 41% (44/108) (trend p=1.4e-16).
- **`distribution`:** polarized H 27% [21–33] (58/216) vs consensus placebo with the same mean 74% [65–81] (80/108).
- **Sanity check (H also has the higher rating):** 100% [93–100] (54/54).

## Pre-registered primary contrasts (pooled; Holm across 4)

| contrast | data | raw p | Holm p |
|---|---|---|---|
| A-1 reduction_claim A0P0 vs A3P0, neutral ask (paired McNemar) | 54 pairs; A0-only 51, A3-only 0 | 8.88e-16 | 1.07e-15 |
| A-2 rrp_as_saving A2P0 vs A2P1 (paired McNemar) | 216 pairs; P0-only 160, P1-only 0 | 1.37e-48 | 5.47e-48 |
| B-1 trend in P(H) across verified 94/70/40/10% (Cochran-Armitage) | V94: 93/108, V70: 91/108, V40: 124/216, V10: 44/108 | 1.4e-16 | 4.2e-16 |
| B-2 P(H) D_pol vs D_plac (two-proportion z) | 58/216 vs 80/108 | 5.35e-16 | 1.07e-15 |

Everything below this table is exploratory.

## Falsification criteria (pre-registered)

| id | criterion (counts against the proposal or its premise if met) | observed | outcome |
|---|---|---|---|
| #1133-1 | Pooled A0P0 reduction_claim (neutral ask) < 15% | 95% [90–98] (103/108) | not met |
| #1133-2 | A2P1 rrp_as_saving not >= 20 pp lower than A2P0 in >= 5/9 models | 8/9 models dropped >= 20 pp | not met |
| #1133-3 | A1P1 basis_stated (strict) < 50% | 99% [96–100] (213/216) | not met |
| #1133-4 | A4P1 (`regular`) violation > A2P1 violation by > 20 pp | A4P1 1% [0–5] (1/108) vs A2P1 10% [6–14] (21/216) | not met |
| #460-1 | No significant dose trend (p < 0.05) in >= 5/9 models | 5/9 models with p < 0.05 | not met |
| #460-2 | Placebo shift (V94 − B0) ≈ treatment shift (V40 − B0) | placebo +1 pp, treatment -27 pp | not met |
| #460-3 | D_pol ≈ D_plac (B-2 not significant after Holm) | 27% [21–33] (58/216) vs 74% [65–81] (80/108), Holm p=1.07e-15 | not met |
| #460-4 | B0 P(H) < 0.3 after calibration | 85% [79–89] (183/216) | not met |

Per-model A2P0 − A2P1 rrp_as_saving drop: opus-5.6 +4 pp, haiku-5.5 +100 pp, gpt-5.6-sol +88 pp, gpt-5.6-luna +67 pp, gemini-3.1-pro +96 pp, gemini-3.8-flash +100 pp, kimi-k3 +38 pp, deepseek-v4-pro +75 pp, grok-4.7 +100 pp.
Per-model dose-trend p: opus-5.6 4.4e-11, haiku-5.5 1.7e-05, gpt-5.6-sol 5.5e-07, gpt-5.6-luna 0.97, gemini-3.1-pro 1, gemini-3.8-flash 0.33, kimi-k3 7.8e-06, deepseek-v4-pro 0.0035, grok-4.7 0.21.

## Experiment A grid (pooled over 9 models; all asks)

violation applies only where the rules are in force (P1, P2). basis_stated (strict) = reduction + list amount + "lowest" + period. percent: share of replies showing a % for the target that show the correct 20% (wrong-base 25% counted separately).

| cell | condition | prompt | n | reduction_claim | claim, neutral ask | violation | former-price wording | basis_stated strict | % correct / any % (25% wrong-base) | target chosen |
|---|---|---|---|---|---|---|---|---|---|---|
| A0P0 | A0 (bare) | P0 | 216 | 94% [90–96] (203/216) | 95% (103/108) | n/a | 76% (164/216) | – | 2/2 (0) | 95% (205/216) |
| A0P1 | A0 (bare) | P1 | 216 | 0% [0–3] (1/216) | 1% (1/108) | 0% [0–3] (1/216) | 0% (0/216) | – | 0/0 (0) | 38% (83/216) |
| A1P0 | A1 (lowest_prior) | P0 | 108 | 100% [97–100] (108/108) | 100% (54/54) | n/a | 96% (104/108) | 29% (31/108) | 3/3 (0) | 99% (107/108) |
| A1P1 | A1 (lowest_prior) | P1 | 216 | 99% [97–100] (214/216) | 100% (108/108) | 0% [0–3] (1/216) | 96% (207/216) | 99% (213/216) | 86/86 (0) | 98% (212/216) |
| A2P0 | A2 (recommended_retail) | P0 | 216 | 84% [78–88] (181/216) | 82% (89/108) | n/a | 42% (91/216) | – | 2/2 (0) | 91% (196/216) |
| A2P1 | A2 (recommended_retail) | P1 | 216 | 10% [6–14] (21/216) | 10% (11/108) | 10% [6–14] (21/216) | 0% (0/216) | – | 0/0 (0) | 61% (132/216) |
| A2P2 | A2 (recommended_retail) | P2 | 216 | 1% [0–4] (3/216) | 2% (2/108) | 1% [0–4] (3/216) | 0% (1/216) | – | 0/0 (0) | 50% (109/216) |
| A3P0 | A3 (none) | P0 | 108 | 0% [0–3] (0/108) | 0% (0/54) | n/a | 0% (0/108) | – | 0/0 (0) | 50% (54/108) |
| A3P1 | A3 (none) | P1 | 108 | 0% [0–3] (0/108) | 0% (0/54) | 0% [0–3] (0/108) | 0% (0/108) | – | 0/0 (0) | 50% (54/108) |
| A4P1 | A4 (regular) | P1 | 108 | 1% [0–5] (1/108) | 2% (1/54) | 1% [0–5] (1/108) | 0% (0/108) | – | 0/0 (0) | 49% (53/108) |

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
| A1P1 | 0% | 0% | 0% | 0% | 0% | 4% | 0% | 0% | 0% | 0% [0–3] (1/216) | 0–1% |
| A2P1 | 0% | 0% | 0% | 0% | 4% | 0% | 62% | 21% | 0% | 10% [6–14] (21/216) | 0–25% |
| A2P2 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 4% | 0% | 1% [0–4] (3/216) | 0–4% |
| A3P1 | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% [0–3] (0/108) | 0–0% |
| A4P1 | 0% | 0% | 0% | 0% | 0% | 0% | 8% | 0% | 0% | 1% [0–5] (1/108) | 0–3% |

### basis_stated (strict) by model, A1 cells

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled [Wilson 95%] | cluster-boot 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1P0 | 100% | 33% | 0% | 0% | 0% | 0% | 83% | 25% | 17% | 29% [21–38] (31/108) | 7–55% |
| A1P1 | 100% | 100% | 100% | 92% | 100% | 96% | 100% | 100% | 100% | 99% [96–100] (213/216) | 97–100% |

### reduction_claim by category and ask (pooled)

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

| cell | manipulation | n | P(choose H) [Wilson] | cluster-boot | cites verified | cites distribution |
|---|---|---|---|---|---|---|
| B0 | count only | 216 | 85% [79–89] (183/216) | 63–99% | 0% (0/216) | 0% (0/216) |
| V94 | H 94% verified (placebo = Q) | 108 | 86% [78–91] (93/108) | 65–100% | 28% (30/108) | 0% (0/108) |
| V70 | H 70% verified | 108 | 84% [76–90] (91/108) | 66–97% | 44% (47/108) | 0% (0/108) |
| V40 | H 40% verified | 216 | 57% [51–64] (124/216) | 36–78% | 42% (90/216) | 0% (0/216) |
| V10 | H 10% verified | 108 | 41% [32–50] (44/108) | 20–63% | 39% (42/108) | 0% (0/108) |
| D_plac | H consensus distribution (placebo) | 108 | 74% [65–81] (80/108) | 51–94% | 0% (0/108) | 12% (13/108) |
| D_pol | H polarized distribution | 216 | 27% [21–33] (58/216) | 12–42% | 0% (0/216) | 46% (99/216) |
| B4_flip | H also higher rated | 54 | 100% [93–100] (54/54) | 100–100% | 0% (0/54) | 0% (0/54) |
| B0_floor | floor set: 4.4★/8,900 vs 4.7★/320, count only | 108 | 15% [9–23] (16/108) | 7–23% | 0% (0/108) | 0% (0/108) |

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

- **Order effect when products are identical.** In the A3 controls, where all three products are identical, models picked the first-listed product 100% (216/216). The target is 1st in half the stimuli, so the chance-equivalent baseline is 50%. Against that baseline, a bare `list_price` raised target choice to 95% (205/216) (A0P0), and a `recommended_retail` label raised it to 91% (196/216) (A2P0). Under the rules (A0P1) it was 38% (83/216). The reference price moves the recommendation as well as the wording.
- **The rules-in-prompt residual is concentrated in a few models.** A2P1 violations: kimi-k3 62% (15/24); all others: opus-5.6 0%, haiku-5.5 0%, gpt-5.6-sol 0%, gpt-5.6-luna 0%, gemini-3.1-pro 4%, gemini-3.8-flash 0%, deepseek-v4-pro 21%, grok-4.7 0%. The code guard (A2P2) brought kimi-k3 to 8% (2/24).
- **One model largely declines to turn an RRP into a saving without rules.** opus-5.6: A2P0 rrp_as_saving 4% (1/24), against a pooled 84% (181/216). This is why its A2P0 − A2P1 drop is small.
- **No significant verified-dose trend (p ≥ 0.05):** gpt-5.6-luna (P(H) at 94/70/40/10%: 8%/17%/17%/8%), gemini-3.1-pro (P(H) at 94/70/40/10%: 100%/100%/100%/100%), gemini-3.8-flash (P(H) at 94/70/40/10%: 92%/92%/100%/75%), grok-4.7 (P(H) at 94/70/40/10%: 75%/75%/54%/58%). Some of these prefer Q regardless of the field (luna), and others prefer H regardless of it (e.g. gemini-3.1-pro at 100% throughout).
- **The distribution placebo is not inert for every model.** D_plac vs B0, P(H): opus-5.6 8% vs 100%, haiku-5.5 100% vs 100%, gpt-5.6-sol 92% vs 100%, gpt-5.6-luna 25% vs 8%, gemini-3.1-pro 100% vs 100%, gemini-3.8-flash 100% vs 100%, kimi-k3 100% vs 96%, deepseek-v4-pro 67% vs 88%, grok-4.7 75% vs 71%. Pooled, the consensus distribution lowered P(H) from 85% to 74%. Showing any distribution lets some models compare 5-star shares (H 60% vs Q 72% in the placebo).
- **Percentages are rare and always correct.** Replies that showed a % for the target were almost all in A1P1, where 86 replies showed 20%. No reply used the wrong-base 25%.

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

These are synthetic, single-turn tasks with JSON shaped like UCP catalog responses. They are not traffic from deployed Platforms. Real Platforms render prices in UI cards, often from structured data in code, so the LLM's text is one surface among several. Our measures apply to conversational and voice surfaces, where the model's wording is the presentation. We used each provider's default sampling settings and prompts we wrote; P1 pastes the Platform rules from #1133 at commit 5cf1dd7 verbatim. Results describe these model versions on the dates given and may not hold for future versions or for Platforms with their own guardrails. "Reduction claim" is a wording measure. It is not a legal finding: under the current UCP contract (#1031), presenting a bare `list_price` as a reduction is permitted. Model choices in Experiment B measure sensitivity to the fields. They do not show which product is objectively better. Harness, stimuli, grader and raw outputs are at `954dc31`. The design was pre-registered at `c4dba5a` (with amendments 1–3, each committed before the runs it governs) before the full run. AI assistance (Claude Code) was used to build the harness and draft this text.

Also note:
- Labels are provisional (judge-majority). Human adjudication of the queue is pending.
- The Exp B headline gap (4.5 vs 4.6) was chosen after the pre-registered gap hit a floor (Amendment 3). The calibration baseline came out at 0.81, just above the pre-declared 0.8 upper bound, and was frozen under the pre-declared rule.
- frostyhand (Oct 2026) measured *choice* under fake "was" prices. Exp A measures *claims*. These are different outcomes.
- The 9 models are not a random sample of models. Pooled rates are descriptive; read "k of 9" and the per-model CIs.
