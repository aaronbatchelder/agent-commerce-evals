I implemented this PR (at 5cf1dd7) as a working Business: https://ucp.aaronbatchelder.com · [code](https://github.com/aaronbatchelder/ucp-catalog-reference) · [notes, with each rule mapped to its test](https://github.com/aaronbatchelder/ucp-catalog-reference/blob/main/docs/PR1133-IMPLEMENTATION.md)

Background: after [an eval of how Claude-based shopping agents respond to marketing tactics](https://github.com/aaronbatchelder/claude-marketing-susceptibility-eval) in February, I drafted a similar vendor extension in September. Yours is more complete, so I've switched to it.

It covers one variant for each of the six types, plus two controls (a bare `list_price` and no `list_price`). Every response validates against both this PR's schemas and main's. It also includes a Platform-side function that applies each presentation rule, with one test per rule.

Open questions, most important first:

1. **Which version "defines `list_price_basis`"?** Two MUSTs depend on it, and it isn't named. Is it the protocol version or the capability version?
2. **`reduced_at` is optional for `lowest_prior` / `lowest_before_campaign`,** but `window_days` is counted back from it. Should it be required for those two types?
3. **Percentage base and rounding aren't stated.** The 12-day example is 10.53%. Should the spec say "not rounded up"?
4. **There's no type for US-style "was" prices.** A former price offered for a reasonable period (FTC 16 CFR 233.1; Merchant Center's 30-of-200-days rule) is closest to `regular`, which can never be a reduction. Is that intended?
5. **`display_text` "MUST NOT contain amounts",** but the examples say "30 days". Monetary amounts only?
6. **The `list_price` descriptions still say "typically shown as a strikethrough",** which conflicts with the new rules.

Five smaller questions are in the notes. I'm also running a multi-model eval of how agents phrase each basis type, with and without these rules, and will post the results here.

(Built with Claude Code; I reviewed it.)
