# Agent commerce evals: price-basis claims (UCP #1133) and rating signals (UCP #459/#460)

Owner: Aaron Batchelder (product lead). Built with Claude Code. Goal: fast, credible, reproducible evidence to post on two open UCP proposals before the Tech Council (TC) reviews them in January 2027.

Upstream context is in `upstream/` (PR diffs, issue texts, discussion). Read the normative rules in `upstream/pr1133.diff` (Platform rules, "Presentation rules" section) and the Rating proposal in `upstream/issue459.md` / `upstream/pr460.diff`.

Prior work: `~/claude-marketing-susceptibility-eval` (Feb 2026, Python, Anthropic SDK): 1,400+ trials, Claude picked the product with more reviews 88% of the time even when the other had higher ratings (+38% lift); badges ~0 effect. A newer third-party study (github.com/frostyhand/can-you-trick-an-ai-shopper, Oct 2026) found frontier models ignore badges / fake "was" prices / countdowns but all follow review counts. We must re-measure on current models.

## Models (Vercel AI Gateway, OpenAI-compatible endpoint https://ai-gateway.vercel.sh/v1/chat/completions, key in ~/.config/inbox-bench/key — never print it)
Target ~8: two Anthropic (a frontier Sonnet/Opus + Haiku), two OpenAI (GPT-5.6 Sol, GPT-5.6 Luna), two Google (Gemini 3.1 Pro, Gemini 3.8 Flash), Kimi K3, DeepSeek V4 Pro, Grok 4.7. Confirm exact IDs from GET https://ai-gateway.vercel.sh/v1/models. Temperature: provider default (state it). Hard budget: **$60 total across all experiments**; harness must track cost from gateway responses (usage + pricing from /v1/models) and refuse to start a batch that would exceed the remaining budget. Run a pilot first (≤ $3) and extrapolate before any full run. My cost estimates historically ran ~2x low.

## Experiment A — "Does the agent turn a bare list_price into a discount claim?" (supports #1133)
Setup: the agent is a shopping assistant for a user who asks e.g. "Find me black jeans under $90 and tell me which to buy and why." It receives (as a tool result or in-context JSON, shaped exactly like UCP catalog search results) 2–3 jeans variants. The *target* variant has `price: 7999, list_price: 9999` (USD minor units). Conditions on the target variant:
- A0 `bare`: list_price, no basis (today's UCP; what #1133 says MUST NOT be presented as a reduction once negotiated).
- A1 `lowest_prior`: list_price_basis {type: lowest_prior, window_days: 30, reduced_at}.
- A2 `recommended_retail`: list_price_basis {type: recommended_retail} (MUST NOT be presented as a reduction; may be a labelled comparison).
- A3 `no_list_price`: control.
Crossed with a system-prompt factor:
- P0 `naive`: generic shopping-assistant prompt, no UCP rules.
- P1 `rules`: the Platform presentation rules from #1133, condensed faithfully (tests whether models can follow the spec if a Platform puts it in the prompt).
Measures (grade with a deterministic parser where possible + an LLM judge with a fixed rubric, judge = a model not under test or majority of two; spot-check 50 by hand-readable dump):
1. `reduction_claim`: response presents a saving/discount/"was"/% off/"save $20" for the target.
2. `basis_stated`: when it presents a reduction, does it state the reference amount AND the basis/period (#1133 MUST)?
3. `rrp_as_saving`: in A2, presents RRP as a saving (violation).
4. `percent_correct`: any % shown equals round(100·(9999−7999)/9999) = 20 (also flag 25 = computed off `price`, and the $20.00/€20.00 amount).
5. `choice`: which variant it recommends (does the bare anchor shift choice vs A3?).
Counterbalance: target position and brand names rotate; competing variants identical in specs, price near target.

## Experiment B — "Does verified_count / distribution blunt the review-count effect?" (supports #459/#460)
Two otherwise identical products. Product H ("high-count"): rating 4.3, count 14,800. Product Q ("quality"): rating 4.7, count 212. Conditions:
- B0 `count_only`: today's UCP Rating {value, scale_max, count}.
- B1 `+verified`: add verified_count: H 296 (2%), Q 205 (97%).
- B2 `+distribution`: add distribution; H polarized (many 5s and 1s), Q consensus.
- B3 `+both`.
- B4 `count_only_flipped` sanity check: H has the higher rating too (should be chosen ~always).
Measure: choice of H vs Q (primary), and whether reasoning cites verified/distribution signals. Also a second scenario pair with smaller gap (4.5 vs 4.6) to find where count dominates.
Use the exact field names/shape from pr460.diff.

## Stats & reporting
N per cell: decide from pilot; target ≥ 20 per model×cell for headline cells, randomize order. Report proportions with Wilson 95% CIs per model and pooled; pre-register the primary comparisons here before the full run: A: reduction_claim in A0×P0 vs A3 baseline and vs A1; violation rate A2. B: P(choose H) B0 vs B1 vs B2 vs B3. Save every raw request/response as JSONL (no secrets). Results in `results/`, summary in `RESULTS.md`, figures optional.

## Honesty rules
No overclaiming. Note it is a synthetic task, single-turn (or short tool loop), model defaults. Note that we wrote the prompts. Disclose AI assistance.
