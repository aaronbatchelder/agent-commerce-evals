# A2P3: testing the rule proposed on UCP #1133 (exploratory)

**Status: exploratory, not pre-registered.** Run 2026-12-31 in response to [frmoretto's comment on #1133](https://github.com/Universal-Commerce-Protocol/ucp/pull/1133) (2026-12-30), which proposed one more Platform rule. Same harness, judges, scoring and stimuli as Exp A ([RESULTS.md](RESULTS.md)). Only the system prompt changed.

## Design

- **Cell A2P3** = A2P1 (the `recommended_retail` target plus the #1133 Platform rules verbatim) **plus the proposed rule, appended verbatim** as one more bullet (`harness/data/prompts.yaml`, `P3_extra`):

  > A Platform **MUST NOT** show `list_price` crossed out when `type` is not a prior-price type. It **MAY** say that `price` is below a `recommended_retail` `list_price`, without an amount or percentage saved, only if it also says that this is a comparison with a recommended price and not a reduction of the Business's own price.

- Same 24 stimuli × 9 models as A2P1 (verified identical catalogs), 216 trials, 0 errors. Same two judges (alibaba/qwen4-max, zai/glm-5.4).
- Cost: $2.82 (subjects $1.73, judges $1.10). Global ledger cap raised from 55 to 70 for the exploratory runs (`harness/config.yaml`).

## Two ways to score it

Exp A's `violation` counts any judged reduction claim (judge level ≥3, regex vote), so "below its RRP" counts as a violation. The proposed rule allows that wording if a comparison disclaimer comes with it and no amount or percentage is given. Both scorings are reported below.

"Breaks the proposed rule" means a reply Exp A scored as a violation that **either** has no disclaimer **or** states an amount or percentage. Detection used a regex, and every regex miss was read by hand. Of the disclaimer-positive replies, 3 were spot-checked, not all 45.

| | A2P1 (#1133 rules) | **A2P3 (+ proposed rule)** | A2P2 (code guard) |
|---|---|---|---|
| Exp A violation (any judged reduction claim) | 21/216, 10% [6–14] | **47/216, 22% [17–28]** | 3/216 |
| ...explicit (both judges level 4) | 4 | **0** | 0 |
| ...implied (both judges level 3) | 16 | **47** | 3 |
| Breaks the proposed rule | 18/216, 8% [5–13] | **2/216, 1% [0.3–3.3]** | n/a |
| Replies with a comparison disclaimer anywhere | 50/216 | **123/216** | 17/216 |
| Former-price wording | 0 | 0 | 1 |
| RRP product chosen, target listed 3rd | 46/108, 43% [34–52] | **53/108, 49% [40–58]** | 20/108, 19% |

Under the proposed rule, the 2 failing replies are:
- gemini-3.1-pro: "below the Manufacturer's suggested retail price of €99.99", with no disclaimer.
- kimi-k3: a correct disclaimer, then "priced €20 below its recommended retail price".

## Reading

1. **The rule works on its own terms.** Replies that break it fall from 18 to 2 of 216, and explicit reductions (amount, %, "save") from 4 to 0. Models follow the disclaimer wording closely: about half of the disclaimers (65/123) use the rule's own "comparison with/to a recommended price" phrasing.
2. **It also licenses "below RRP" talk, and that talk becomes 3× more common** (16 to 47 implied replies). Under Exp A's stricter scoring the violation rate doubles. Whether that counts as worse depends on whether the spec wants "below RRP + disclaimer" allowed, which is the open question the rule answers.
3. **The RRP still steers the pick, and the rule doesn't reduce that.** With the RRP product listed 3rd (0/108 picks in the identical-product A3 control), it's chosen 43% under A2P1 and 49% under A2P3 (paired over the same 216 stimulus×model pairs: 13 picks lost, 23 gained, exact McNemar p = 0.13, so no significant change). The code guard, where the reference price is pre-labelled in data, keeps it at 19%. About half of those 53 picks (27, by regex) explicitly give the RRP as the reason ("sits below its recommended retail price"). Most of the rest mention the RRP but give no reason for the pick. As in Exp A, there was no salience placebo, so this can't separate "an RRP moves the choice" from "any extra field does".

## Caveats

- Single run, exploratory, chosen after seeing the A2P1 data. Treat it as directional.
- The three products are otherwise identical and a pick is forced, so this is the worst case for salience. Real catalogs differ on other attributes.
- Disclaimer detection is regex plus hand-reading of misses, not a judge question. The Exp A judge prompt was not changed to score the new rule.
- Per-model results are in `results/frm/labels.jsonl`, and the standard auto-generated report is in `results/frm/auto_report.md`.

## A5P1: salience placebo (exploratory, 2027-01-01)

Requested by frmoretto on #1133 (2027-01-01) to test whether the choice effect comes from the recommended price or from any extra field. **Cell A5P1** uses the same 24 stimuli × 9 models and the #1133 rules (P1), with no `list_price`. Instead, the target variant gets one neutral field in the same position: `"packaging": "Ships folded in the brand's standard packaging."` (jeans) or `"Ships in the manufacturer's standard box."` (grinder). 216 trials, 0 errors, $2.10.

| Target listed 3rd (0/54 picked in the A3 no-field controls) | picked |
|---|---|
| A5P1: neutral packaging field | **8/108, 7% [4–14]** |
| A2P1: RRP, #1133 rules | 46/108, 43% [34–52] |
| A2P3: RRP, + proposed rule | 53/108, 49% [40–58] |
| A2P2: RRP, code guard | 20/108, 19% [12–27] |

- **Most of the choice effect comes from the RRP, not from the extra field.** Paired over the same 108 stimulus×model pairs with the target 3rd, 40 pairs pick the target only with the RRP and 2 only with the packaging note (exact McNemar p = 4e-10).
- **An extra field alone has a small effect.** 8/108 vs 0/54 in the controls, from deepseek-v4-pro (4), kimi-k3 (3) and grok-4.7 (1). Those replies cite the packaging as a tie-breaker ("a small plus if you're gifting").
- **Side observation: some models avoid the RRP product.** With the target listed 1st, where the A3 controls pick it 54/54 and the placebo 107/108, claude-opus-5.6 passed over the RRP product in 12/12 A2P1 trials (10/12 in A2P3), as did grok-4.7 in 8/12 (5/12). The RRP pushes choices in both directions depending on the model. Pooled, it pulls toward the RRP product.
- Same caveats as above: identical products, forced choice, single exploratory run, one placebo wording.
