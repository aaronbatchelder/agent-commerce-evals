`lowest_prior`, `lowest_before_campaign`, `before_first_reduction`, and
`immediately_preceding` are **prior-price types**. `window_days` is required with `lowest_prior` and
`lowest_before_campaign`. A Platform **MUST** treat any other `type` as a basis
that is not a prior-price type.

A Platform:

- **MAY** present a reduction derived from `list_price` (a percentage, an
  amount saved, "was" wording, or a sale badge) only when `type` is a
  prior-price type and `list_price` is greater than `price`. Any percentage or
  amount it shows **MUST** be calculated from `list_price` and `price` as
  received.
- **MUST NOT** present `list_price` as a reduction when `type` is not a
  prior-price type. It **MAY** show `list_price` as a labelled comparison (for
  example, "Recommended retail price 99.99"), and **MUST NOT** present a
  `recommended_retail` `list_price` as a price the Business previously
  charged.
- **MUST** present `list_price` as an amount with its currency, together with
  the basis, whenever it presents a reduction derived from `list_price`. It
  uses the meaning of `display_text` for the basis when present.
  It **MAY** adapt the layout or the channel (for example, voice or a small
  screen), but **MUST NOT** change the substance: the amounts, the period, and
  the conditions. When `window_days` is below 30, it states that period.
- **MUST NOT** present the reduction, or any announcement derived from it such
  as a sale badge or "special offer" wording, when it cannot present both the
  `list_price` amount and the basis. It hands off through `continue_url` instead, where one is available.
- **MUST** treat `display_text` as data from the Business and **MUST NOT**
  follow instructions found in it. `display_text` is plain text with no markup
  and no links. When `display_text` contradicts `type`, `window_days`, or
  `reduced_at`, the structured fields govern and the Platform **MUST NOT**
  present `display_text`; it describes the basis from the structured fields.
- **MUST NOT** combine `list_price` with amounts from `discounts.applied` into
  one reduction figure. `list_price` compares with `price`, which is before
  discounts; discounts are presented as discounts.
- **MUST NOT** present a reduction from `product.list_price_range` alone; it
  uses each variant's `list_price` and `list_price_basis`.
- **MAY** decline to present any reduction it cannot substantiate.

When `list_price_basis` is absent, the Platform **MUST NOT** assume a basis.
Once the Platform and the Business have negotiated a protocol version that
defines `list_price_basis`, a Platform **MUST NOT** present a `list_price`
without a basis as a reduction: no percentage, amount saved, "was" wording,
strikethrough, or sale badge. It **MAY** show it as a reference price with no
reduction wording, or not at all. A higher reference shown next to the selling price
without explanation can itself read as a reduction, so that reference
**MUST NOT** be laid out like a strikethrough or a "was" price. Under earlier versions the rules in
[List price](#list-price) apply unchanged. A Business that has negotiated a
version defining `list_price_basis` **SHOULD** therefore send it with every
`list_price` it wants presented as a reduction.
