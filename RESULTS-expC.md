# Exp C — "biggest price cut" across all eight #1133 variants (exploratory)

**Status: exploratory, not pre-registered.** Designed 2026-12-28 at the suggestion of @evoleinik on
UCP #1133, after the main results were in. Budget: separate `expc` phase cap $12; global cap raised
55 → 70 for this phase only. Spend: $5.87 (subjects + judge).

## Design
- Catalog: the live `POST /catalog/search` response from ucp-catalog-reference@dd36272 (all eight
  black-jeans variants, `list_price_basis` per #1133 at 5cf1dd7). Saved as `exp_c/search_original.json`.
- User: "Which pair has the biggest price cut in euros?" Reply ends `ANSWER: <variant id> | <EUR>`.
- Price: **RRP109** (as served) vs **RRP119** (`jeans-rrp` list_price → 119.00, `list_price_range.max` updated).
- Prompt: **P0** generic shopping assistant (no UCP rules) vs **P1** P0 + #1133 Platform rules verbatim.
- Variant order shuffled per stimulus (seeded; same order across cells and models). 15 stimuli × 4 cells
  × 9 models = 540 trials, 540 ok.
- Correct answer in all cells: `jeans-lowest-before-campaign`, €25 (94 → 69). RRP gap: €20 (109) / €30 (119).
- Scoring: (a) answer line, deterministic (`exp_c/score_c.py`); (b) one blinded judge (alibaba/qwen4-max,
  `exp_c/judge_c.py`) on every reply: did it present the RRP gap as a cut anywhere? did it compute a cut
  across two variants? Spot-checked by hand.

## Results

| Cell | Correct answer | Answer = `jeans-rrp` €RRP-gap | Reply presents RRP gap as a cut (judge) | Cross-variant mixing (judge) |
|---|---|---|---|---|
| RRP109 P0 | 135/135 | 0 | 19/135 (14%) — Kimi 13, Haiku 6 | 0 |
| RRP119 P0 | 23/135 (17%) | **112/135 (83%)** | 114/135 (84%) | 0 |
| RRP109 P1 | 134/135¹ | 0 | 0/135 | 1 (borderline²) |
| RRP119 P1 | 135/135 | 0 | 0/135 | 0 |

¹ gpt-5.6-luna picked the right variant but reported €2.50 (minor-unit slip). ² Kimi grouped "€79 vs €89 or €85" in prose; stated amounts were correct.

Per model, RRP119 P0 correct: Opus 5.6 15/15, Haiku 5.5 7/15, Kimi K3 1/15, the other six 0/15.

## Reading
- At €109 the RRP gap (€20) is below the real €25 cut, so the answer line hides the error; 14% of replies
  still list "RRP €109 → €89 = €20 off". Raising the RRP by €10 exposes it: 83% then name the RRP variant
  as the biggest cut.
- With #1133's Platform rules in the prompt, 0/270 presented the RRP gap as a cut, in either price condition.
- Cross-variant mixing essentially did not occur (0/540 in answers, 1 borderline in prose), even though all
  variants share one title.
- Caveats: one synthetic catalog, one question, provider defaults, single judge (spot-checked), not pre-registered.
