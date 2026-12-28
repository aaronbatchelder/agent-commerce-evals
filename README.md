# agent-commerce-evals

Evals of how LLM shopping agents present reference prices and ratings from
[Universal Commerce Protocol](https://github.com/Universal-Commerce-Protocol/ucp) catalog data.
Built to inform UCP PR #1133 (`list_price_basis`) and issue #459 / PR #460 (rating distribution, verified counts).

- **Exp A** (#1133): does a `list_price` get presented as a saving, and do #1133's Platform rules or a code guard stop it? → [RESULTS.md](RESULTS.md)
- **Exp B** (#459/#460): do review count, `verified_count` and `distribution` change which product an agent picks? → [RESULTS.md](RESULTS.md)
- **Exp C** (exploratory, suggested on #1133): "Which pair has the biggest price cut?" across all eight #1133 variants → [RESULTS-expC.md](RESULTS-expC.md)

Design and pre-registration: [DESIGN.md](DESIGN.md), [PREREGISTRATION.md](PREREGISTRATION.md) (kept locally, published after the run; amendments disclosed).
Reviews: [REVIEW-design.md](REVIEW-design.md), [REVIEW-results.md](REVIEW-results.md).
Harness: `harness/` (Python; models via Vercel AI Gateway). Raw responses: `results/`.
Reference Business used in Exp C: [ucp-catalog-reference](https://github.com/aaronbatchelder/ucp-catalog-reference).

Built with Claude Code; reviewed by me.
