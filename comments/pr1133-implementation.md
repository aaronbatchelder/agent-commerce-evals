I implemented this PR at 5cf1dd7 as a working Business. Here's what I found, in case it helps before TC review.

**Live:** https://ucp.aaronbatchelder.com ([discovery](https://ucp.aaronbatchelder.com/.well-known/ucp) · `POST /catalog/search` with `{"query":"black jeans"}`)
**Code:** https://github.com/aaronbatchelder/ucp-catalog-reference ([implementation notes, with each rule mapped to its test](https://github.com/aaronbatchelder/ucp-catalog-reference/blob/main/docs/PR1133-IMPLEMENTATION.md))

Some background on why I care: in February I ran [an eval of whether Claude-based shopping agents fall for marketing tactics](https://github.com/aaronbatchelder/claude-marketing-susceptibility-eval) (1,400+ trials, including tool-using agents). Price anchoring shifted choices by roughly 10–15%, and review counts much more. That led me to draft a vendor extension in September along the same lines as this PR (`list_price_basis` with prior-price/MSRP bases), so an agent could tell a real prior price from a bare anchor. Yours is more complete, so I've moved the catalog to your shape and retired mine.

What it covers:
- One variant for each of the six well-known types, plus two controls (a bare `list_price`, and no `list_price`). Each prior-price `list_price` is computed from the seller's own price history, so `lowest_prior` really is the lowest price over the window.
- Every response validates against this PR's schemas *and* the current main schemas, so the field is additive. Negative fixtures confirm that `dependentRequired` rejects a basis without `list_price` on both variant and item.
- A pure Platform-side function (`src/platform.ts`) that returns what a conforming Platform may show (nothing, a labelled comparison, or a reduction), with the spec sentence quoted next to each rule and one test per rule. That includes the "-11%", 12-day and RRP examples.

Questions I couldn't settle from the text, most important first:

1. **Which version "defines `list_price_basis`"?** Two MUSTs are gated on it: the Business "MUST NOT rely on `list_price_basis`… unless…" rule and the Platform rule for a missing basis. Neither side can implement the gate until it's named. Is the gate the protocol version or the capability version? The field sits in shared `types/`, so it could be either.
2. **Is only the missing-basis rule meant to be version-gated?** The rules for a basis that *is* present have no version condition. I apply them under every version, which is never less restrictive than the alternative.
3. **`reduced_at` is optional for `lowest_prior` / `lowest_before_campaign`, but their definitions are anchored on it** ("`window_days` … counted back from `reduced_at`"). Should it be in `then.required` for those two types? Both spec examples include it.
4. **The percentage formula and its rounding aren't stated.** The "-11%" example implies `(list_price − price) / list_price`, but the 12-day example gives 10.53%, which is 11% rounded or 10% truncated. Given C-330/23, should it say "not rounded up"? I round down.
5. **US-style "was" prices have no type to use.** Outside the EU, the usual lawful basis is a former price offered for a reasonable period (FTC 16 CFR 233.1; Merchant Center's 30-of-200-days rule). That's closest to `regular`, which can never be a reduction. A US Business would have to give up "was" pricing or label it `lowest_prior` when it isn't. Is that intended? Possible fixes: a prior-price type for "former price offered for a stated period", or letting `regular` + `window_days` qualify.
6. **`display_text`:** "MUST NOT contain amounts", but the spec's own examples say "30 days" and "12 days". Presumably that means *monetary* amounts. Also, "MUST NOT present `display_text`" when it contradicts the structured fields can't be checked reliably in free text, in any language. A "MAY always describe the basis from the structured fields instead" would be implementable.
7. **Old wording conflicts with the new rules.** The `list_price` descriptions in `variant.json` and `item.json` still say "typically shown as a strikethrough", and the catalog doc still says "MAY adjust `price` / `list_price` directly for strikethrough display".

Five smaller ones are in the notes: whether a labelled RRP may be struck through, `window_days` on other types, how days are counted, the time zone, and dotted vendor `type` values.

I'm also running a multi-model eval of how shopping agents phrase a bare `list_price` versus each basis type, with and without these rules. I'll post the results here.

(Built with Claude Code. I reviewed the code and the findings above.)
