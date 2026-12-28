### Summary

Add two optional fields to `Rating`: `distribution` (per-bucket review counts) and `verified_count` (number of reviews from verified purchasers). These fields help agents distinguish between products with similar ratings but different review profiles.

### Motivation

`Rating` today exposes only `value` and `count`. This can tell you a product has a 4.6-star average from 1,247 reviews, but it loses the signals an agent needs to determine whether that 4.6 actually reflects a high-quality product.

Two products with the same aggregate rating can look very different in practice:

- **Distribution.** A 4.6 average might reflect broad consensus (for example, overwhelmingly five-star reviews) or a highly polarized mix of five-star and one-star reviews, where the average masks meaningful negative signal.
- **Verified-purchase count.** Total review count alone does not differentiate verified purchaser feedback from low-quality or incentivized reviews.

### Goals

- Enable agents to detect bimodal distributions and similar patterns hidden by an aggregate average.
- Enable agents to distinguish verified-purchase signal from total review count.
- Stay additive. No breaking changes, no new endpoints, no new transports.

### Non-Goals

- Review excerpts (`reviews[]`) — Deferred to a dedicated EP. 
- Recency / window-based re-aggregation — Deferred to a follow-up EP. Time-windowed aggregation introduces additional complexity beyond the scope of this proposal.

### Detailed Design

## Schema

Two optional properties added to `Rating`:

```json
"distribution": {
  "type": "object",
  "description": "Per-bucket review counts so agents can detect patterns like bimodal distributions that an average would obscure. Sum of bucket counts SHOULD equal `count`.",
  "required": ["buckets"],
  "additionalProperties": false,
  "properties": {
    "buckets": {
      "type": "array",
      "minItems": 1,
      "description": "One entry per discrete scale value. Continuous scales bucket at integers by default; producers grading at half-integers MAY include half-integer bucket values.",
      "items": {
        "type": "object",
        "required": ["value", "count"],
        "additionalProperties": false,
        "properties": {
          "value": {
            "type": "number",
            "description": "Bucket value on the rating scale. MUST fall within `scale_min`/`scale_max`."
          },
          "count": {
            "type": "integer",
            "minimum": 0,
            "description": "Number of reviews at this bucket value."
          }
        }
      }
    }
  }
},
"verified_count": {
  "type": "integer",
  "minimum": 0,
  "description": "Number of reviews from verified purchasers. MUST be less than or equal to `count`. The definition of \"verified\" is business-defined (e.g., purchase confirmed, identity-linked)."
}
```

Both fields are independently optional — producers can populate either, both, or neither.

## Worked example

```json
{
  "id": "prod_aurora_phone",
  "title": "Aurora Phone",
  "description": { "plain": "Flagship phone with all-day battery." },
  "price_range": {
    "min": { "amount": 79900, "currency": "USD" },
    "max": { "amount": 89900, "currency": "USD" }
  },
  "rating": {
    "value": 4.6,
    "scale_max": 5,
    "count": 1247,
    "distribution": {
      "buckets": [
        { "value": 5, "count": 820 },
        { "value": 4, "count": 280 },
        { "value": 3, "count": 90 },
        { "value": 2, "count": 35 },
        { "value": 1, "count": 22 }
      ]
    },
    "verified_count": 1100
  }
}
```

### Risks and Mitigations

- **Backward compatibility.** Fully additive. Existing producers keep working; existing consumers ignore unknown fields. 
- **Distribution invariant is SHOULD, not MUST.** The invariant is that `sum(buckets[].count)` equals `count` — bucket counts and the total describe the same reviews. Producers that read both atomically will have exact equality. Producers whose backends serve the two values from separate queries may see transient drift; SHOULD lets them remain valid.
- **Security and performance.** No new attack surface, no new request paths, no PII. Payload growth bounded by `scale_max - scale_min + 1` distribution buckets (typically 5) plus one scalar field.


### Test Plan

- **Schema validation.** Required fields enforced; missing required fields rejected; payloads with any combination of optional new fields validate. Bucket value outside `scale_min`/`scale_max` rejected; `verified_count > count` rejected. Existing fixtures without the new fields validate unchanged.
- **Conformance fixtures.** Three fixtures added to the conformance suite: full payload, distribution-only, and a legacy producer (pre-extension fixture only).



### Graduation Criteria

**Working Draft → Candidate:**

- [ ] Schema merged.
- [ ] Unit and integration tests are passing.
- [ ] TC majority vote to advance.

**Candidate → Stable:**

- [ ] Adoption feedback has been collected and addressed.
- [ ] TC majority vote to advance.

### Implementation History

* [2026-05-19]: Proposal submitted.
* [YYYY-MM-DD]: TC approved "Provisional"; capability enters "Working Draft".
* [YYYY-MM-DD]: TC approved advancement to "Candidate".
* [YYYY-MM-DD]: TC approved "Implemented"; capability enters "Stable".


### Code of Conduct

- [x] I agree to follow this project's Code of Conduct

---
cafe24-sbmoon: Adding an implementer's data point from Cafe24, a commerce platform that hosts online stores for merchants in Korea.

+1 to both fields. One suggestion on `verified_count`.

"Reviews from verified purchasers" can be read as reviews by anyone who has bought from the store. We found it more useful to check each review against the product it is about: a review counts as verified only when its author has a delivered order that contains this product. A purchase requirement on the review form doesn't settle this on its own, because reviews written by store staff skip that check and reviews created through integrations never go through the form. So `verified_count` can be lower than `count` even on stores that require a purchase to post.

Could the description say that verification is evaluated per review and against this product, while leaving the bar itself (e.g., purchase confirmed, delivered, identity-linked) business-defined? That would also let a per-review flag in the deferred `reviews[]` EP add up to `verified_count`.

On that deferred `reviews[]`: we self-host a vendor extension, `ai.cafe24.shopping.reviews`, that adds a short review list to products in Catalog Search and Lookup. Each review has a numeric `score` on the product's `rating` scale, a `body` (`Description`, plain text), `created_at`, and `verified_purchase`, plus an optional `author_display_name` (masked for buyers) and `media`. 

Two things we'd suggest the EP cover:
- **One source for the list and the aggregate.** Our list is a newest-first sample of the reviews that `rating.count` counts. Both use the same filter (private reviews and replies are excluded), so the list doesn't show reviews that the aggregate leaves out.
- **Review text is untrusted input.** Agents read it directly, so we strip URLs, invisible characters, and markup-like characters, cap the length, and return no reviewer IDs or order numbers.

Is anyone already preparing the dedicated EP? If not, we'd be glad to draft it from this implementation whenever the maintainers think the timing is right. We'd rather coordinate here than open a parallel thread.


---
tdjin-stripe: I came across this proposal after reading #460.
The test plan says schema validation rejects `verified_count > count` and out-of-range bucket values, but those are defined in sibling fields, which JSON Schema can't compare automatically, so #460's schema will accept both without some rule.
I recommend stating these as semantic MUSTs covered by fixtures that validate conformance - requiring count when either new field is present (dependentRequired), and requiring unique bucket values so consumers can't double-count.

Example that I expect is structurally valid under #460 but breaks the rules:
```
{ "value": 4.6, "scale_max": 5, "count": 10, "verified_count": 2000,
  "distribution": { "buckets": [ { "value": 9, "count": 6 }, { "value": 9, "count": 4 } ] } }
```
It has verified_count above count, an out-of-scale bucket, and a duplicate bucket value.

Here's how we could prevent this in the spec:
```
- verified_count: "Number of reviews from verified purchasers, evaluated per review against this product. MUST be ≤ count. The verification bar is business-defined."
- distribution.buckets: "Each value MUST be unique and within scale_min/scale_max."
```

We'd then add negative fixtures (extension to what you've got in your test plan): verified_count > count, an out-of-scale bucket, duplicate bucket values, and verified_count with no count, etc.

---
cafe24-sbmoon: Following up from an implementer's side. We agree with stating these two rules as MUSTs and adding the negative fixtures.

Judging "verified" per review, as we do, and counting both numbers over the same set of reviews makes `verified_count <= count` easy to satisfy. What counts as "verified" can stay business-defined.

A reviews list needs the same per-review flag. Our self-hosted extension, `ai.cafe24.shopping.reviews` (schema: https://cafe24.ai/api/ucp/schemas/shopping/reviews.json), has `verified_purchase` on each review, and its list comes from the same reviews that `rating.count` counts. We mention it only as a reference, not as a change to this PR. As noted earlier, we are glad to help draft the dedicated EP once the maintainers think the timing is right.
