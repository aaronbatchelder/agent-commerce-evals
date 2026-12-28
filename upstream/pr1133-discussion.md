
---
google-cla 2026-11-22T07:45:47Z: Thanks for your pull request! It looks like this may be your first contribution to a Google open source project. Before we can look at your pull request, you'll need to sign a Contributor License Agreement (CLA).

View this [failed invocation](https://github.com/Universal-Commerce-Protocol/ucp/pull/1133/checks?check_run_id=137138277189) of the CLA check for more information.

For the most up to date status, view the checks section at the bottom of the pull request.

---
frmoretto 2026-11-23T14:03:48Z: Thanks for picking this up from #1031, @lbajsarowicz. I read it at 5cf1dd7.

The four prior-price types follow Art. 6a(2), (3) and (5) of Directive 98/6/EC, with `window_days` covering the shorter period in (4), and `regular` and `recommended_retail` stay outside the reduction rules. Keying the Platform rules on the declared type alone, with unknown types never shown as a reduction, is the right default.

One adjacent point, probably for a follow-up rather than this PR. The EU note puts genuinely personalised reductions outside Art. 6a, but those prices meet a different rule: Art. 6(1)(ea) of the Consumer Rights Directive asks the trader to tell the consumer, where applicable, that the price was personalised on the basis of automated decision-making. Identity linking already lets a Business return personalized pricing to an agent, and nothing in the response says whether such a price was set that way. A flag or a disclosure code next to `price` would let the Business state it and the Platform pass it on.

Francesco Marinoni Moretto

---REVIEW ihoosain: 
