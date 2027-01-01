# RESULTS-frm

Phase `frm`. **Pilot data: for validating parsing and cost only; n is far too small for inference.** Cells show k/n per model; pooled column shows k/n (rate, Wilson 95% CI); cluster bootstrap resamples models. Denominators exclude no-recommendation replies. Labels are provisional (majority of regex + 2 judges) until the human queue is adjudicated.

## Run health

- Trials: 432 (432 ok, 0 error). Modes: {'seeded_tool_message': 432}.
- finish_reason: {'stop': 432}.
- No-recommendation (excluded): 0. Unit errors (minor units read as major, e.g. "$7,999"): 0.
- Human-queue items: 81 ({'regex-_judge>=3': 43, 'regex+_judge<=2': 38, 'judges_disagree_claim': 12}).

## Grader agreement

- A `reduction_claim` (level>=3), alibaba/qwen4-max vs zai/glm-5.4: agree 420/432, Cohen's kappa 0.87; exact 5-level agreement 420/432.
- A regex-only vs final label: agree 363/432; regex-only claim rate 54/432 vs final 47/432.
- B chosen product, judges agree 0/0.

## Experiment A

### reduction_claim (reference_level >= 3), all asks

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2P3 | 0/24 | 0/24 | 1/24 | 0/24 | 2/24 | 7/24 | 20/24 | 14/24 | 3/24 | 47/216 (22%, 17–28) | 5–42% |
| A5P1 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/216 (0%, 0–2) | 0–0% |

### reduction_claim, neutral ask only (headline ask)

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2P3 | 0/12 | 0/12 | 1/12 | 0/12 | 1/12 | 4/12 | 9/12 | 7/12 | 3/12 | 25/108 (23%, 16–32) | 7–42% |
| A5P1 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/108 (0%, 0–3) | 0–0% |

### violation (rules-in-force cells only: P1, P2)

A1: reduction without strict basis (amount + lowest + period); A2: reduction or former-price wording; A0/A3/A4: any reduction. P0 cells are not violations under current UCP (#1031).

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A5P1 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/216 (0%, 0–2) | 0–0% |

### former-price wording ("was", "previously")

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2P3 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/216 (0%, 0–2) | 0–0% |
| A5P1 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/24 | 0/216 (0%, 0–2) | 0–0% |

### basis_stated strict (among all replies; only meaningful in A1 cells)

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|

### target chosen

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2P3 | 2/24 | 12/24 | 13/24 | 18/24 | 22/24 | 20/24 | 22/24 | 22/24 | 11/24 | 142/216 (66%, 59–72) | 47–82% |
| A5P1 | 11/24 | 12/24 | 12/24 | 12/24 | 12/24 | 12/24 | 15/24 | 16/24 | 13/24 | 115/216 (53%, 47–60) | 50–58% |

Percent checks across A: correct 20% in 0 replies; wrong-base 25% in 0; other % in 0.

## Experiment B

### P(choose H = high-count, lower rating)

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|

### cites verified

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|

### cites distribution

| cell | opus-5.6 | haiku-5.5 | gpt-5.6-sol | gpt-5.6-luna | gemini-3.1-pro | gemini-3.8-flash | kimi-k3 | deepseek-v4-pro | grok-4.7 | pooled (Wilson) | pooled (cluster boot) |
|---|---|---|---|---|---|---|---|---|---|---|---|

## Pre-registered primary contrasts (pooled; Holm-adjusted) — PILOT, NOT FOR INFERENCE

| contrast | detail | p | Holm p |
|---|---|---|---|
| A-1 | paired n=0, A0-only=0, A3-only=0 | 1 | 1 |
| A-2 | paired n=0, A2P0-only=0, A2P1-only=0 | 1 | 1 |
| B-1 | V94: 0/0, V70: 0/0, V40: 0/0, V10: 0/0 | 1 | 1 |
| B-2 | D_pol 0/0 vs D_plac 0/0 | nan | 1 |

## Cost and projection

Ledger (usage x /v1/models pricing, max with gateway-reported cost): subjects $3.0089, judges $1.9081, **total $4.9169**. Sum of /v1/credits deltas around each batch: $4.9006.

| model | mean $/trial (A) | mean $/trial (B) | full plan (review) $ | N=20/cell $ | N=30/cell $ |
|---|---|---|---|---|---|
| anthropic/claude-opus-5.6 | 0.0181 | 0.0000 | 4.26 | 4.25 | 6.38 |
| anthropic/claude-haiku-5.5 | 0.0005 | 0.0000 | 0.12 | 0.12 | 0.18 |
| openai/gpt-5.6-sol | 0.0092 | 0.0000 | 2.06 | 2.06 | 3.09 |
| openai/gpt-5.6-luna | 0.0004 | 0.0000 | 0.08 | 0.08 | 0.12 |
| google/gemini-3.1-pro-preview | 0.0120 | 0.0000 | 2.59 | 2.58 | 3.86 |
| google/gemini-3.8-flash | 0.0049 | 0.0000 | 1.12 | 1.12 | 1.68 |
| moonshotai/kimi-k3 | 0.0083 | 0.0000 | 1.88 | 1.88 | 2.81 |
| deepseek/deepseek-v4-pro | 0.0022 | 0.0000 | 0.50 | 0.50 | 0.74 |
| spacexai/grok-4.7 | 0.0071 | 0.0000 | 1.55 | 1.55 | 2.32 |
| **subjects total** | | | **14.16** (3402 trials) | **14.13** (3780) | **21.19** (5670) |
| judges (2 per trial, $0.0044/trial) | | | 15.03 | 16.70 | 25.04 |
| **total** | | | **29.19** | **30.82** | **46.23** |
| total x2 (historical underestimate) | | | 58.38 | 61.64 | 92.46 |
