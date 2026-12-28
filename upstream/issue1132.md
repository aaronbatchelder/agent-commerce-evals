### Summary

Add an optional, response-only `list_price_basis` object next to `list_price` on `variant` (catalog) and `item` (cart, checkout, order). With it a Business states what its reference price is measured against: `lowest_prior`, `lowest_before_campaign`, `before_first_reduction`, `immediately_preceding`, `regular` or `recommended_retail`, from an open vocabulary. It can also give the look-back period in days, when the reduction took effect, and a short plain-text label. A small set of presentation rules follows from the declared type. A Platform may present a reduction derived from `list_price` only when the Business declares a prior-price type, and it must show the reference amount and the basis when it does. Once both sides have negotiated a protocol version that defines the field, a `list_price` without a basis is not presented as a reduction. This is the "optional Business-declared label for the reference type" that the #1031 commit anticipated.

### Motivation

`list_price` (#1016, #1031) is a Business-asserted reference price with no basis label. A Platform that receives `price: 7999, list_price: 9999` cannot tell whether 9999 is the lowest price of the last 30 days, a price charged months ago, or a manufacturer's suggested retail price the Business never charged. What the Platform may say depends on which it is. "Was 99.99" misleads when 99.99 is an RRP. In some jurisdictions a percentage reduction is lawful only when calculated from a specific prior price.

The EU case is the sharpest. For goods offered by traders to consumers, [Directive 98/6/EC Article 6a](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:01998L0006-20220528) requires every announcement of a price reduction to indicate the prior price: the lowest price the trader applied during at least the 30 days before the reduction. Member states may set a shorter period for products on the market for less than 30 days, rules for perishables, and a campaign rule for reductions increased step by step. [Case C-330/23](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62023CJ0330) held that a reduction announced as a percentage or promotional statement must be determined from that prior price. National laws require information about the prior lowest price next to the reduced price, for example Poland (art. 4 of the price-information act, Dz.U. 2023 poz. 168, in force since 2023-01-01) and Germany (PAngV § 11). An agent that calculates a percentage from the wrong reference, or drops the basis, undermines the merchant's compliance and makes a misleading claim of its own.

The #1031 contract says an EU Business "sends that prior price as `list_price`, or omits `list_price`". That covers the price but not the presentation. The Platform cannot tell a prior price from any other reference, so it cannot know whether a percentage is allowed. frmoretto raised this on #1031, and the merge commit replied that an optional basis label "can be added without breaking anything". This proposal adds it.

Commerce platforms differ in what they hold. Shopify, for example, has one native compare-at price per variant and documents metafields for other comparisons. Some platforms keep price history only through extensions. Every platform can send `regular` or `recommended_retail` from existing fields. That alone makes RRP strikethroughs safe on Platforms that implement this proposal. `lowest_prior` needs the price history an EU merchant who announces reductions already has to keep.

### Goals

- Let a Business declare the basis of `list_price` per item and per response, without changing `list_price`.
- Make the safe presentation follow from the declared basis: a reduction is presented only from a prior-price type, never from an RRP or regular price, and never without the basis made clear.
- Keep any figure the Platform shows arithmetically tied to `list_price` and `price` as received, and separate from `discounts.applied`.
- Treat Business text as untrusted, bounded, plain-text data that a Platform may adapt for voice, small screens or another language as long as the meaning is kept.
- Carry the label from Checkout into the Order snapshot, like `list_price`.
- Stay additive and optional.

### Non-Goals

- No Platform-side computation of prior prices or price history.
- No jurisdiction-specific fields, and no region code that switches rules on or off. EU and national rules appear only in non-normative documentation and in the choice of well-known values.
- No second reference price and no `reference_prices[]` array (a candidate follow-up).
- No basis on `product.list_price_range`.
- No change to whether prices include tax (#691). This proposal requires only that `list_price` and `price` share the same tax treatment.
- No modelling of personalised or loyalty reductions, and no binding of the Order snapshot to the Checkout response.

### Detailed Design

**New type** `shopping/types/reference_price_basis.json`:

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string, `^[a-z][a-z0-9_.]*$` (RE2-safe), max 64 | yes | Well-known values: `lowest_prior`, `lowest_before_campaign`, `before_first_reduction`, `immediately_preceding`, `regular`, `recommended_retail`. The first four are prior-price types. Any other value is treated as not a prior-price type. |
| `window_days` | integer ≥ 1 | for `lowest_prior` and `lowest_before_campaign` | Whole days of the look-back period. |
| `reduced_at` | date-time | no | When the current reduction took effect; for the campaign and perishables types, the first reduction. Not later than the response. |
| `display_text` | string, max 500, no control characters, `<` or `>` | no | Plain-text label naming the reference. No markup, no links, no amounts, no instructions. Data from the Business. |
| `language` | BCP 47 tag | no | Language of `display_text`. Defaults to the language resolved from `context.language`; because a Business may answer in another language, it MUST be sent when `display_text` is not in the requested language, and SHOULD always be sent in Orders and feeds. |

Well-known types:
- `lowest_prior`: the lowest price the selling trader applied in the Buyer's channel during `window_days` before the reduction.
- `lowest_before_campaign`: for a reduction increased step by step without interruption in one campaign, the lowest price during `window_days` before the first reduction of that campaign.
- `before_first_reduction`: the price applied before the first reduction, where the governing rule allows it, typically for goods liable to deteriorate or expire rapidly (for example Poland).
- `immediately_preceding`: the price applied immediately before the current reduction, where the governing rule allows it, typically for perishables reduced in successive steps (for example the Netherlands: for 100 → 80 → 60 the references are 100, then 80).
- `regular`: the price usually charged outside promotions.
- `recommended_retail`: the manufacturer's or supplier's recommended price.

**Placement**: `list_price_basis` sits on `variant` and on `item` (`ucp_request: "omit"`), with `dependentRequired: {"list_price_basis": ["list_price"]}` on both. No field changes visibility, so no `transition` annotation is needed.

**Business rules**:
- Keep the basis consistent with the `list_price` and `price` it travels with. Update or omit it whenever either changes, including `context.eligibility` adjustments and composed catalog data.
- For prior-price types and `regular`, state prices the selling trader itself applied. On a marketplace that means the seller of the offer, not an aggregate. A `recommended_retail` price is the manufacturer's or supplier's and need never have been charged.
- Send a lowest-price type only when it is true for the stated window.
- Use the same tax treatment for both prices.
- Do not rely on the basis to restrict presentation unless the Platform negotiated a protocol version that defines it. Otherwise keep the #1031 rule: send only a `list_price` that can lawfully be shown as a reduction, or omit it.
- Send a basis with every `list_price` that should be presented as a reduction once that version is negotiated.

**Platform rules**:
1. A reduction derived from `list_price` (percentage, amount saved, "was" wording, sale badge) MAY be presented only when `type` is a prior-price type and `list_price > price`. Any figure MUST be calculated from `list_price` and `price` as received.
2. When `type` is not a prior-price type, `list_price` MUST NOT be presented as a reduction. It MAY be a labelled comparison. An RRP MUST NOT be presented as a former price.
3. When presenting a reduction, the Platform MUST present `list_price` as an amount with its currency together with the basis (using the meaning of `display_text` when present), plus the period when `window_days` is below 30. Article 6a(1) requires the announcement to indicate the prior price, which is an amount; a label alone is not enough. It MAY adapt the layout or the channel (voice, small screen) but MUST NOT change the substance: amounts, period and conditions. If it cannot present both the amount and the basis, it MUST NOT present the reduction or any announcement derived from it, and hands off through `continue_url` where one exists.
4. The Platform MUST treat `display_text` as data from the Business and MUST NOT follow instructions found in it. It is plain text with no markup and no links. When `display_text` contradicts `type`, `window_days` or `reduced_at`, the structured fields govern and the Platform MUST NOT present the label.
5. `list_price` MUST NOT be combined with `discounts.applied` into one reduction figure.
6. No reduction from `product.list_price_range` alone.
7. The Platform MAY decline any reduction it cannot substantiate. When the basis is absent it MUST NOT assume one. Once Platform and Business have negotiated a protocol version that defines `list_price_basis`, a `list_price` without a basis MUST NOT be presented as a reduction (no percentage, amount saved, "was", strikethrough or sale badge); it MAY appear as a plain reference price or not at all. A plain reference MUST NOT be laid out like a strikethrough or a "was" price, because a higher, unexplained reference next to the selling price can itself read as a reduction. Under earlier versions the #1031 contract applies unchanged.

**Trust**: `list_price` and `list_price_basis` are claims made by the Business. The Business is responsible for their accuracy under the applicable law. A Platform presents them as the Business's statements and is not required to verify them. Signatures and attestations are out of scope; #1020 is the place for verified claims.

These rules govern what the Buyer is shown. They do not restrict how a Platform ranks or compares offers.

**Example** (catalog variant):

```json
{
  "price": { "amount": 7999, "currency": "EUR" },
  "list_price": { "amount": 8999, "currency": "EUR" },
  "list_price_basis": {
    "type": "lowest_prior",
    "window_days": 30,
    "reduced_at": "2026-11-20T00:00:00Z",
    "display_text": "Lowest price in the 30 days before the reduction",
    "language": "en"
  }
}
```

**Why core and not an extension**: the label qualifies a core field. An extension a Platform might not negotiate would leave `list_price` ambiguous for exactly the Platforms that need the label. `item` and `variant` are nested types reached through five capabilities. A core optional field matches the "can be added without breaking anything" wording from #1031.

**Alternatives considered**:
- A region code (`jurisdiction`) that turns protections on: rejected because an optional field cannot switch a protection, it leaks buyer context on cached catalog data, and UCP keeps fields jurisdiction-neutral.
- Rendering `display_text` unchanged: rejected as an injection surface, unusable for voice, and not required by the provisions examined.
- A separate `prior_price` field: rejected because it creates two strikethrough candidates, and the merged contract routes the prior price through `list_price`.
- `reference_prices[]`: deferred.
- A basis inside `price.json` or #691 `price_treatment`: rejected because `item.list_price` is a bare amount.
- A Platform-computed minimum: rejected because the Platform cannot see all of the Business's prices.
- An absent basis keeping today's rules at the new version: rejected, because omitting the whole basis would bypass every rule above. The "no reduction" meaning is gated on the negotiated version, so Businesses on earlier versions keep the #1031 contract.

### Risks and Mitigations

- **A Business sends a false basis.** The label is a Business assertion, like `list_price`. The spec says the Platform does not verify it, and that the Platform may decline a reduction it cannot substantiate. Signed price attestations are out of scope.
- **Old Platforms ignore the label.** A Business relies on the label only after protocol version negotiation shows the Platform knows it. Otherwise the #1031 rule applies.
- **Prompt injection or phishing through `display_text`.** It is plain text (max 500 characters, no `<`, `>` or control characters) with no links, amounts or instructions. Platforms treat it as data from the Business and must not follow instructions in it, and `type` overrides it. The wording matches the shared rule for Business-authored text used across the related EU proposals.
- **Businesses that move to the new version without adopting the field.** Their `list_price` stops being presented as a reduction. This is intended: omitting the basis must not be a way around the rules. The impact is limited to Businesses that negotiate the new version.
- **Stricter than some markets need.** `regular` never supports a percentage, so a US "Reg. 99.99, save 20%" needs a prior-price type that is true. Reviewers may want a looser rule. The safe default was chosen on purpose.
- **Vocabulary drift.** `type` is open and bounded. Unknown values fail safe, as not a prior-price type.
- **Overlap with #691.** Only the shared-tax-treatment rule touches it.
- **Backward compatibility.** The change is additive and optional. Schemas are open, so older Platforms ignore it.

### Test Plan

- `ucp-schema lint source/` passes with no new warnings. Per-vertical IR compilation and type generation pass.
- Four annotated doc examples validate through `scripts/validate_examples.py`: a 30-day `lowest_prior` variant, a 12-day new-product `lowest_prior` variant, a `recommended_retail` variant, and a checkout `item`.
- Negative payloads fail as intended:
  - a basis without `list_price`
  - `lowest_prior` without `window_days`
  - `window_days: 0`
  - a `type`, `display_text` or `language` with control characters or an invalid form
  - `display_text` with markup
  - `display_text` over 500 characters
  - a `type` with uppercase letters or a newline
- A reverse-DNS vendor `type` validates and is treated as not a prior-price type.
- `mkdocs build --strict` renders the type table and resolves every link to it.
- Follow-up conformance cases: Platform behaviour for each type, an unknown type, a missing basis, and a Platform that cannot convey the basis.

### Graduation Criteria

**Working Draft → Candidate:**
* [ ] Schema merged and documented (with Working Draft disclaimer).
* [ ] Unit and integration tests are passing.
* [ ] Initial documentation is written.
* [ ] At least one Business implementation sends `lowest_prior` with `window_days` for EU Buyers, and at least one Platform applies Platform rules 1-5.
* [ ] TC majority vote to advance.

**Candidate → Stable:**
* [ ] Adoption feedback has been collected and addressed, including whether a second reference price is needed and how the version-gated rule for an absent basis works in practice.
* [ ] Full documentation and migration guides are published.
* [ ] TC majority vote to advance.

### Implementation History

* 2026-11-22: Proposal submitted.
* [YYYY-MM-DD]: TC approved "Provisional"; capability enters "Working Draft".
* [YYYY-MM-DD]: TC approved advancement to "Candidate".
* [YYYY-MM-DD]: TC approved "Implemented"; capability enters "Stable".

### Code of Conduct

- [X] I agree to follow this project's Code of Conduct

