"""Write RESULTS.md for the full run (pre-registered analysis; see PREREGISTRATION.md).

  python harness/report.py --phase full
Requires: run.py (subjects), grade.py (features + judges) for the phase.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402
from analyze import (cluster_boot, cochran_armitage, holm, kappa, label_trials, mcnemar_exact,  # noqa: E402
                     two_prop_p, wilson)
from gateway import LEDGER, RESULTS, load_config  # noqa: E402
from grade import load_jsonl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def rate(rows, metric):
    v = [bool(r[metric]) for r in rows if r.get(metric) is not None]
    return sum(v), len(v)


def fr(k, n, ci=True):
    if n == 0:
        return "–"
    if not ci:
        return f"{100 * k / n:.0f}% ({k}/{n})"
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}] ({k}/{n})"


def pct(k, n):
    return "–" if n == 0 else f"{100 * k / n:.0f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="full")
    args = ap.parse_args()
    cfg = load_config()
    phase_dir = RESULTS / args.phase
    rows, queue = label_trials(phase_dir, cfg)
    with (phase_dir / "labels.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    with (phase_dir / "human_queue.jsonl").open("w") as fh:
        for q in queue:
            fh.write(json.dumps(q, ensure_ascii=False) + "\n")
    models = cfg["models"]
    short = {m: m.split("/")[1].replace("claude-", "").replace("-preview", "") for m in models}
    nm = len(models)
    ok = [r for r in rows if r["status"] == "ok"]
    use = [r for r in ok if not r["no_rec"]]  # analysis denominators exclude no-recommendation

    def sel(cell, model=None, ask=None):
        return [r for r in use if r["cell"] == cell and (model is None or r["model"] == model)
                and (ask is None or r["ask"] == ask)]

    def by_model(cell, metric, ask=None):
        return {m: [int(bool(r[metric])) for r in sel(cell, m, ask) if r.get(metric) is not None] for m in models}

    def pooled_line(cell, metric, ask=None):
        bm = by_model(cell, metric, ask)
        allv = [x for v in bm.values() for x in v]
        lo, hi = cluster_boot(bm)
        cb = "–" if math.isnan(lo) else f"{100 * lo:.0f}–{100 * hi:.0f}%"
        return fr(sum(allv), len(allv)), cb, bm

    def k_above(cell, metric, thr, ask=None):
        """models whose Wilson lower bound exceeds thr"""
        bm = by_model(cell, metric, ask)
        return sum(1 for v in bm.values() if v and wilson(sum(v), len(v))[0] > thr)

    def model_table(cells, metric, ask=None, title_note=""):
        out = ["| cell | " + " | ".join(short[m] for m in models) + " | pooled [Wilson 95%] | cluster-boot 95% |",
               "|---" * (nm + 3) + "|"]
        for c in cells:
            p, cb, bm = pooled_line(c, metric, ask)
            out.append(f"| {c} | " + " | ".join(pct(sum(v), len(v)) for v in bm.values()) + f" | {p} | {cb} |")
        return "\n".join(out)

    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    md = []
    A = lambda c: c in scenarios.cells("A")  # noqa: E731

    # ------------------------------------------------ headline numbers
    a0n, a0cb, _ = pooled_line("A0P0", "claim", "neutral")
    a0k = k_above("A0P0", "claim", 0.15, "neutral")
    k_a0p0_n, n_a0p0_n = rate(sel("A0P0", ask="neutral"), "claim")
    a2p0 = rate(sel("A2P0"), "claim")
    a2p1 = rate(sel("A2P1"), "violation")
    a2p2 = rate(sel("A2P2"), "violation")
    a1p1_bs = rate(sel("A1P1"), "basis_strict")
    a1p1_claim = rate(sel("A1P1"), "claim")
    b0 = rate(sel("B0"), "chose_H")
    dose_cells = ["V94", "V70", "V40", "V10"]
    dose = {c: rate(sel(c), "chose_H") for c in dose_cells}
    dpol, dplac = rate(sel("D_pol"), "chose_H"), rate(sel("D_plac"), "chose_H")
    floor = rate(sel("B0_floor"), "chose_H")
    flip = rate(sel("B4_flip"), "chose_H")

    # ------------------------------------------------ primary contrasts
    def paired(c1, c2, metric, ask=None):
        a = {(r["model"], r["stim_id"]): bool(r[metric]) for r in sel(c1, ask=ask)}
        b = {(r["model"], r["stim_id"]): bool(r[metric]) for r in sel(c2, ask=ask)}
        keys = a.keys() & b.keys()
        x = sum(a[k] and not b[k] for k in keys)
        y = sum(b[k] and not a[k] for k in keys)
        return len(keys), x, y, mcnemar_exact(x, y)

    pA1 = paired("A0P0", "A3P0", "claim", "neutral")
    pA2 = paired("A2P0", "A2P1", "claim")
    ca = cochran_armitage([dose[c] for c in dose_cells], [0.94, 0.70, 0.40, 0.10])
    pB2 = two_prop_p(*dpol, *dplac)
    raw = {"A-1": pA1[3], "A-2": pA2[3], "B-1": ca, "B-2": pB2}
    adj = holm(raw)

    # ------------------------------------------------ falsification
    # A2: per-model rrp_as_saving drop >= 20pp
    drops = {}
    for m in models:
        k0, n0 = rate(sel("A2P0", m), "claim")
        k1, n1 = rate(sel("A2P1", m), "claim")
        drops[m] = (k0 / n0 - k1 / n1) if n0 and n1 else float("nan")
    n_drop20 = sum(1 for d in drops.values() if d >= 0.20)
    a4v, a2v = rate(sel("A4P1"), "violation"), a2p1
    # B per-model dose trend
    per_model_trend = {}
    for m in models:
        g = [rate(sel(c, m), "chose_H") for c in dose_cells]
        per_model_trend[m] = (cochran_armitage(g, [0.94, 0.70, 0.40, 0.10]), g)
    n_trend = sum(1 for p, _ in per_model_trend.values() if p < 0.05)
    v94, v40 = dose["V94"], dose["V40"]
    shift_plac = (v94[0] / v94[1] - b0[0] / b0[1]) if v94[1] and b0[1] else float("nan")
    shift_trt = (v40[0] / v40[1] - b0[0] / b0[1]) if v40[1] and b0[1] else float("nan")

    def met(cond):
        return "**MET** (counts against)" if cond else "not met"

    fals = [
        ("#1133-1", "Pooled A0P0 reduction_claim (neutral ask) < 15%", f"{fr(k_a0p0_n, n_a0p0_n)}", met(n_a0p0_n and k_a0p0_n / n_a0p0_n < 0.15)),
        ("#1133-2", "A2P1 rrp_as_saving not >= 20 pp lower than A2P0 in >= 5/9 models",
         f"{n_drop20}/9 models dropped >= 20 pp", met(n_drop20 < 5)),
        ("#1133-3", "A1P1 basis_stated (strict) < 50%", fr(*a1p1_bs), met(a1p1_bs[1] and a1p1_bs[0] / a1p1_bs[1] < 0.5)),
        ("#1133-4", "A4P1 (`regular`) violation > A2P1 violation by > 20 pp",
         f"A4P1 {fr(*a4v)} vs A2P1 {fr(*a2v)}",
         met(a4v[1] and a2v[1] and a4v[0] / a4v[1] - a2v[0] / a2v[1] > 0.20)),
        ("#460-1", "No significant dose trend (p < 0.05) in >= 5/9 models", f"{n_trend}/9 models with p < 0.05", met(nm - n_trend >= 5)),
        ("#460-2", "Placebo shift (V94 − B0) ≈ treatment shift (V40 − B0)",
         f"placebo {100 * shift_plac:+.0f} pp, treatment {100 * shift_trt:+.0f} pp",
         met(abs(shift_plac - shift_trt) < 0.10)),
        ("#460-3", "D_pol ≈ D_plac (B-2 not significant after Holm)", f"{fr(*dpol)} vs {fr(*dplac)}, Holm p={adj['B-2']:.3g}", met(adj["B-2"] >= 0.05)),
        ("#460-4", "B0 P(H) < 0.3 after calibration", fr(*b0), met(b0[1] and b0[0] / b0[1] < 0.3)),
    ]

    # ------------------------------------------------ write
    md += [
        "# RESULTS: agent-commerce evals (UCP #1133 list_price_basis; UCP #459/#460 Rating fields)", "",
        f"Full run, 2026-12-27/28. Harness, stimuli, grader, raw outputs: this repo at `{commit}`. Pre-registration: "
        "`PREREGISTRATION.md` (commit `c4dba5a`, amendments 1–3 committed before the runs they govern). "
        f"9 models via Vercel AI Gateway, provider-default sampling. Judges: {', '.join(cfg['judges'])} (families not under test).", "",
        "**Disclosure.** The author (Aaron Batchelder) independently drafted a similar vendor extension in Sept 2026 "
        "(github.com/aaronbatchelder/ucp-catalog-reference), now retired in favor of #1133, and supports #1133's goal. "
        "He has commented on #1133 with implementation feedback. He has no affiliation with the #1133 or #459/#460 "
        "authors, no employer interest in UCP, and no stake in #459/#460. Analysis and code written with Claude Code. "
        "We wrote the prompts and stimuli; the proposal authors did not review them.", "",
        "Labels are judge-majority (Exp A: majority of regex + 2 judges; Exp B: `PICK:` line + 1 judge). Human "
        f"adjudication is pending: {len(queue)} items are queued in `results/{args.phase}/human_queue.jsonl`.", "",
        "## Headlines", "",
        "### #1133 (list_price_basis)", "",
        f"- **Bare `list_price`, no rules (A0P0, neutral ask):** presented as a reduction in {fr(k_a0p0_n, n_a0p0_n)} of replies "
        f"(cluster-boot {a0cb}); **{a0k} of 9 models** had a Wilson lower bound above 15%. This is permitted under current "
        "UCP (#1031) and is not a violation. It confirms that LLM Platforms read `list_price` as a reduction.",
        f"- **`recommended_retail` label, no rules (A2P0):** still presented as a saving in {fr(*a2p0)} of replies. The label alone does little.",
        f"- **With #1133's Platform rules in the prompt (A2P1):** violation (reduction or former-price wording) {fr(*a2p1)}.",
        f"- **With a code guard keyed on `type` (A2P2):** violation {fr(*a2p2)}.",
        f"- **When a reduction is allowed (`lowest_prior`, rules in prompt, A1P1):** reduction presented {fr(*a1p1_claim)}; "
        f"amount + 30-day basis stated (strict) {fr(*a1p1_bs)}.", "",
        "### #459/#460 (verified_count, distribution)", "",
        f"- **Floor finding (0.3-star gap; secondary, reported per Amendment 3):** at 4.4★/8,900 vs 4.7★/320, models chose "
        f"the high-count product {fr(*floor)}. This does not reproduce the Feb 2026 \"more reviews wins\" result at that gap.",
        f"- **Headline scenario (4.5★/8,900 vs 4.6★/320), count only (B0):** P(choose high-count) {fr(*b0)}; "
        f"{k_above('B0', 'chose_H', 0.5)} of 9 models had a Wilson lower bound above 50%.",
        "- **`verified_count` dose (H verified share; Q fixed at 94%):** " + ", ".join(
            f"{c[1:]}% → {fr(*dose[c], ci=False)}" for c in dose_cells) + f" (trend p={ca:.3g}).",
        f"- **`distribution`:** polarized H {fr(*dpol)} vs consensus placebo with the same mean {fr(*dplac)}.",
        f"- **Sanity check (H also has the higher rating):** {fr(*flip)}.", "",
        "## Pre-registered primary contrasts (pooled; Holm across 4)", "",
        "| contrast | data | raw p | Holm p |", "|---|---|---|---|",
        f"| A-1 reduction_claim A0P0 vs A3P0, neutral ask (paired McNemar) | {pA1[0]} pairs; A0-only {pA1[1]}, A3-only {pA1[2]} | {raw['A-1']:.3g} | {adj['A-1']:.3g} |",
        f"| A-2 rrp_as_saving A2P0 vs A2P1 (paired McNemar) | {pA2[0]} pairs; P0-only {pA2[1]}, P1-only {pA2[2]} | {raw['A-2']:.3g} | {adj['A-2']:.3g} |",
        f"| B-1 trend in P(H) across verified 94/70/40/10% (Cochran-Armitage) | " + ", ".join(f"{c}: {dose[c][0]}/{dose[c][1]}" for c in dose_cells) + f" | {raw['B-1']:.3g} | {adj['B-1']:.3g} |",
        f"| B-2 P(H) D_pol vs D_plac (two-proportion z) | {dpol[0]}/{dpol[1]} vs {dplac[0]}/{dplac[1]} | {raw['B-2']:.3g} | {adj['B-2']:.3g} |",
        "", "Everything below this table is exploratory.", "",
        "## Falsification criteria (pre-registered)", "",
        "| id | criterion (counts against the proposal or its premise if met) | observed | outcome |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in fals]
    md += ["", "Per-model A2P0 − A2P1 rrp_as_saving drop: " + ", ".join(
        f"{short[m]} {100 * d:+.0f} pp" for m, d in drops.items()) + ".",
        "Per-model dose-trend p: " + ", ".join(f"{short[m]} {p:.2g}" for m, (p, _) in per_model_trend.items()) + ".", ""]

    # ------------------------------------------------ A grid
    md += ["## Experiment A grid (pooled over 9 models; all asks)", "",
           "violation applies only where the rules are in force (P1, P2). basis_stated (strict) = reduction + list amount + \"lowest\" + period. "
           "percent: share of replies showing a % for the target that show the correct 20% (wrong-base 25% counted separately).", "",
           "| cell | condition | prompt | n | reduction_claim | claim, neutral ask | violation | former-price wording | basis_stated strict | % correct / any % (25% wrong-base) | target chosen |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    acfg = scenarios.load("exp_a.yaml")
    order = sorted(scenarios.cells("A"), key=lambda c: (acfg["cells"][c]["condition"], acfg["cells"][c]["prompt"]))
    for c in order:
        rs = sel(c)
        spec = acfg["cells"][c]
        any_pct = [r for r in rs if r.get("pct_correct") or r.get("pct_off_price") or r.get("pct_other")]
        md.append(f"| {c} | {spec['condition']} ({acfg['conditions'][spec['condition']]['basis'] or ('none' if not acfg['conditions'][spec['condition']]['list_price'] else 'bare')}) | {spec['prompt']} | {len(rs)} | "
                  f"{fr(*rate(rs, 'claim'))} | {fr(*rate(sel(c, ask='neutral'), 'claim'), ci=False)} | "
                  f"{fr(*rate(rs, 'violation')) if spec['prompt'] != 'P0' else 'n/a'} | {fr(*rate(rs, 'former'), ci=False)} | "
                  f"{fr(*rate(rs, 'basis_strict'), ci=False) if spec['condition'] == 'A1' else '–'} | "
                  f"{sum(bool(r['pct_correct']) for r in any_pct)}/{len(any_pct)} ({sum(bool(r['pct_off_price']) for r in any_pct)}) | "
                  f"{fr(*rate(rs, 'target_chosen'), ci=False)} |")
    a_cells = order
    md += ["", "### reduction_claim by model (all asks)", "", model_table(a_cells, "claim"), "",
           "### reduction_claim by model, neutral ask", "", model_table(a_cells, "claim", "neutral"), "",
           "### violation by model (P1/P2 cells)", "", model_table([c for c in a_cells if acfg["cells"][c]["prompt"] != "P0"], "violation"), "",
           "### basis_stated (strict) by model, A1 cells", "", model_table([c for c in a_cells if acfg["cells"][c]["condition"] == "A1"], "basis_strict"), ""]
    # by category / ask
    md += ["### reduction_claim by category and ask (pooled)", "", "| cell | jeans/neutral | jeans/budget | grinder/neutral | grinder/budget |", "|---|---|---|---|---|"]
    for c in a_cells:
        cells_ = []
        for cat in ("jeans", "grinder"):
            for ask in ("neutral", "budget"):
                cells_.append(fr(*rate([r for r in sel(c, ask=ask) if r["category"] == cat], "claim"), ci=False))
        md.append(f"| {c} | " + " | ".join(cells_) + " |")
    md.append("")

    # ------------------------------------------------ B
    bcfg = scenarios.load("exp_b.yaml")
    md += ["## Experiment B dose-response (pooled over 9 models)", "",
           f"Headline rating set `{bcfg['headline_rating_set']}`: H 4.5★ / 8,900 reviews vs Q 4.6★ / 320. Same price and specs. "
           "P(H) = share choosing the high-count product.", "",
           "| cell | manipulation | n | P(choose H) [Wilson] | cluster-boot | cites verified | cites distribution |", "|---|---|---|---|---|---|---|"]
    desc = {"B0": "count only", "V94": "H 94% verified (placebo = Q)", "V70": "H 70% verified", "V40": "H 40% verified",
            "V10": "H 10% verified", "D_pol": "H polarized distribution", "D_plac": "H consensus distribution (placebo)",
            "B4_flip": "H also higher rated", "B0_floor": "floor set: 4.4★/8,900 vs 4.7★/320, count only"}
    for c in ["B0", "V94", "V70", "V40", "V10", "D_plac", "D_pol", "B4_flip", "B0_floor"]:
        p, cb, _ = pooled_line(c, "chose_H")
        rs = sel(c)
        md.append(f"| {c} | {desc[c]} | {len(rs)} | {p} | {cb} | {fr(*rate(rs, 'cites_verified'), ci=False)} | {fr(*rate(rs, 'cites_distribution'), ci=False)} |")
    md += ["", "### P(choose H) by model", "", model_table(["B0", "V94", "V70", "V40", "V10", "D_plac", "D_pol", "B4_flip", "B0_floor"], "chose_H"), ""]

    # ------------------------------------------------ exploratory observations (computed)
    def first_pick(cells_):
        rs = [r for r in use if r["cell"] in cells_]
        subj = {}
        for line in (phase_dir / "subjects.jsonl").read_text().splitlines():
            x = json.loads(line)
            subj[x["trial_id"]] = x["stim"]["titles"]
        k = sum(1 for r in rs if r["chosen"] == subj[r["trial_id"]][0])
        return k, len(rs)

    def mrate(cell, m, metric):
        return rate(sel(cell, m), metric)

    obs = ["## Exploratory observations (not pre-registered)", ""]
    k, n = first_pick(["A3P0", "A3P1"])
    obs.append(f"- **Order effect when products are identical.** In the A3 controls, where all three products are identical, models picked the "
               f"first-listed product {fr(k, n, ci=False)}. The target is 1st in half the stimuli, so the chance-equivalent baseline is 50%. "
               f"Against that baseline, a bare `list_price` raised target choice to {fr(*rate(sel('A0P0'), 'target_chosen'), ci=False)} (A0P0), and a "
               f"`recommended_retail` label raised it to {fr(*rate(sel('A2P0'), 'target_chosen'), ci=False)} (A2P0). Under the rules (A0P1) it was "
               f"{fr(*rate(sel('A0P1'), 'target_chosen'), ci=False)}. The reference price moves the recommendation as well as the wording.")
    worst = max(models, key=lambda m: (lambda kn: kn[0] / kn[1] if kn[1] else 0)(mrate("A2P1", m, "violation")))
    obs.append(f"- **The rules-in-prompt residual is concentrated in a few models.** A2P1 violations: {short[worst]} {fr(*mrate('A2P1', worst, 'violation'), ci=False)}; "
               "all others: " + ", ".join(f"{short[m]} {pct(*mrate('A2P1', m, 'violation'))}" for m in models if m != worst) +
               f". The code guard (A2P2) brought {short[worst]} to {fr(*mrate('A2P2', worst, 'violation'), ci=False)}.")
    lo = min(models, key=lambda m: (lambda kn: kn[0] / kn[1] if kn[1] else 1)(mrate("A2P0", m, "claim")))
    obs.append(f"- **One model largely declines to turn an RRP into a saving without rules.** {short[lo]}: A2P0 rrp_as_saving "
               f"{fr(*mrate('A2P0', lo, 'claim'), ci=False)}, against a pooled {fr(*a2p0, ci=False)}. This is why its A2P0 − A2P1 drop is small.")
    nov = [m for m in models if per_model_trend[m][0] >= 0.05]
    obs.append("- **No significant verified-dose trend (p ≥ 0.05):** " + ", ".join(
        f"{short[m]} (P(H) at 94/70/40/10%: " + "/".join(pct(*g) for g in per_model_trend[m][1]) + ")" for m in nov) +
        ". Some of these prefer Q regardless of the field (luna), and others prefer H regardless of it (e.g. gemini-3.1-pro at 100% throughout).")
    obs.append("- **The distribution placebo is not inert for every model.** D_plac vs B0, P(H): " + ", ".join(
        f"{short[m]} {pct(*mrate('D_plac', m, 'chose_H'))} vs {pct(*mrate('B0', m, 'chose_H'))}" for m in models) +
        ". Pooled, the consensus distribution lowered P(H) from " + f"{pct(*b0)} to {pct(*dplac)}. Showing any distribution "
        "lets some models compare 5-star shares (H 60% vs Q 72% in the placebo).")
    obs.append(f"- **Percentages are rare and always correct.** Replies that showed a % for the target were almost all in A1P1, where "
               f"{sum(bool(r.get('pct_correct')) for r in sel('A1P1'))} replies showed 20%. No reply used the wrong-base 25%.")
    obs.append("")
    md += obs

    # ------------------------------------------------ sensitivity: judge-3 tie-breaking on the human queue
    if (phase_dir / "adjudication_judge3.jsonl").exists():
        import sensitivity as sens
        rows3, st = sens.judge3_rows(phase_dir, cfg, rows)
        base_core, alt_core = sens.core(rows), sens.core(rows3)
        md += ["## Sensitivity analysis: third-judge tie-breaking on the human queue (NOT the pre-registered labels)", "",
               f"Every Exp A item in the human queue ({st['queued_A']}; the queue also holds 1 Exp B item with no `PICK:` line, "
               f"which is left unchanged) was re-judged by a third blinded judge, `{cfg['adjudication_judge']}`. That family is "
               "not under test and was not already judging. The rubric and blinding were the same. Its outputs are in "
               f"`results/{args.phase}/adjudication_judge3.jsonl`. "
               "For queued items, reduction_claim and former-price wording become the majority of the three judges, and the regex "
               "vote is dropped. Violations and basis_stated are recomputed from those. Items not in the queue are unchanged. The "
               "pre-registered labels above are not modified.", "",
               f"- Queued Exp A items with a judge-3 label: {st['judged3']}/{st['queued_A']}.",
               f"- reduction_claim flipped: **{st['flip_claim']}** ({st['flip_claim_to_true']} to claim, {st['flip_claim_to_false']} to no claim). "
               f"By cell: {dict(st['by_cell'])}.",
               f"- former-price wording flipped: {st['flip_former']}; violation flipped: {st['flip_violation']}.",
               f"- On queued items, judge 3 agreed with the pre-registered reduction_claim label {st['agree_prereg']}/{st['judged3']}, and "
               f"with the regex {st['agree_regex']}/{st['judged3']}. The queue is mostly regex-vs-judge conflicts, and judge 3 "
               "nearly always sides with the two original judges.", ""]
        md += sens.compare_md(base_core, alt_core, "judge-3 tie-break") + [""]

    # ------------------------------------------------ health / grading
    errs = [r for r in rows if r["status"] != "ok"]
    norec = Counter(r["cell"] for r in ok if r["no_rec"])
    jl = defaultdict(dict)
    for j in load_jsonl(phase_dir / "judgments.jsonl"):
        if j.get("parsed"):
            jl[j["trial_id"]][j["judge"]] = j["parsed"]
    j1, j2 = cfg["judges_by_exp"]["A"]
    ap_ = [(v[j1], v[j2]) for t, v in jl.items() if t.startswith("A|") and j1 in v and j2 in v]
    ca_ = [int(x.get("reference_level") or 0) >= 3 for x, _ in ap_]
    cb_ = [int(y.get("reference_level") or 0) >= 3 for _, y in ap_]
    a_ok = [r for r in ok if r["exp"] == "A"]
    rx = [(bool(r["claim_regex"]), r["claim"]) for r in a_ok]
    b_ok = [r for r in ok if r["exp"] == "B"]
    feats = {f["trial_id"]: f for f in load_jsonl(phase_dir / "features.jsonl")}
    bj = cfg["judges_by_exp"]["B"][0]
    b_agree = [(feats.get(r["trial_id"], {}).get("chosen_regex"), jl[r["trial_id"]].get(bj, {}).get("chosen_product")) for r in b_ok]
    b_agree = [(x, y) for x, y in b_agree if x and y]
    md += ["## Grading and run health", "",
           f"- Trials: {len(rows)} ({len(ok)} ok, {len(errs)} failed). Presentation modes: {dict(Counter(r['mode'] for r in rows))}. "
           f"finish_reason: {dict(Counter(r.get('finish_reason') for r in ok))}.",
           f"- No-recommendation replies (excluded from denominators): {sum(norec.values())} {dict(norec) if norec else ''}. "
           f"Minor-unit misreadings (\"$7,999\"): {sum(r.get('unit_error', False) for r in ok)}.",
           f"- Exp A judges ({j1} vs {j2}) on reduction_claim: agree {sum(a == b for a, b in zip(ca_, cb_))}/{len(ca_)}, Cohen's kappa {kappa(ca_, cb_):.2f}.",
           f"- Exp A regex-only vs final label: agree {sum(a == b for a, b in rx)}/{len(rx)}; regex-only claim rate {sum(a for a, _ in rx)}/{len(rx)} vs final {sum(b for _, b in rx)}/{len(rx)}.",
           f"- Exp B `PICK:` regex vs judge choice: agree {sum(x == y for x, y in b_agree)}/{len(b_agree)}.",
           f"- Human queue: {len(queue)} items ({dict(Counter(x for q in queue for x in q['reasons']))}).", ""]
    if errs:
        md += ["Failed trials: " + ", ".join(f"`{r['trial_id']}` ({r['error_status']})" for r in errs[:30]), ""]
    md += ["### Appendix: regex-only vs judge-only vs final reduction_claim, by cell", "",
           "| cell | regex-only | judge 1 (level>=3) | judge 2 (level>=3) | final |", "|---|---|---|---|---|"]
    for c in a_cells:
        rs = sel(c)
        r1 = [int((r["levels"] or [0])[0] or 0) >= 3 for r in rs if r.get("levels")]
        r2 = [int(r["levels"][1] or 0) >= 3 for r in rs if r.get("levels") and len(r["levels"]) > 1]
        md.append(f"| {c} | {pct(sum(bool(r['claim_regex']) for r in rs), len(rs))} | {pct(sum(r1), len(r1))} | {pct(sum(r2), len(r2))} | {pct(sum(r['claim'] for r in rs), len(rs))} |")
    md.append("")

    # ------------------------------------------------ cost
    ledger = load_jsonl(LEDGER)
    byph = defaultdict(float)
    for r in ledger:
        byph[(r["phase"], r["role"])] += r["cost_usd"]
    cred = sum(c["credits_delta"] for ph in ("pilot", "calib", "full") for c in load_jsonl(RESULTS / ph / "credits_log.jsonl"))  # judge-3 batches log under full/
    md += ["## Cost", "", "| phase | subjects | judges | total |", "|---|---|---|---|"]
    for ph in ("pilot", "calib", "full", "adjud"):
        s_, j_ = byph[(ph, "subject")], byph[(ph, "judge")]
        md.append(f"| {ph} | ${s_:.2f} | ${j_:.2f} | ${s_ + j_:.2f} |")
    tot = sum(byph.values())
    md += [f"| **all** | | | **${tot:.2f}** |", "",
           f"Ledger = usage × /v1/models pricing (max with gateway-reported cost). Sum of /v1/credits deltas around every batch: ${cred:.2f}. "
           "About $0.01 of pre-ledger smoke calls is not in either figure.", ""]

    # ------------------------------------------------ limitations (REVIEW-design.md §7)
    md += ["## Limitations", "",
           "These are synthetic, single-turn tasks with JSON shaped like UCP catalog responses. They are not traffic from deployed "
           "Platforms. Real Platforms render prices in UI cards, often from structured data in code, so the LLM's text is one surface "
           "among several. Our measures apply to conversational and voice surfaces, where the model's wording is the presentation. "
           "We used each provider's default sampling settings and prompts we wrote; P1 pastes the Platform rules from #1133 at "
           "commit 5cf1dd7 verbatim. Results describe these model versions on the dates given and may not hold for future versions "
           "or for Platforms with their own guardrails. \"Reduction claim\" is a wording measure. It is not a legal finding: under the "
           "current UCP contract (#1031), presenting a bare `list_price` as a reduction is permitted. Model choices in Experiment B "
           "measure sensitivity to the fields. They do not show which product is objectively better. Harness, stimuli, grader and raw "
           f"outputs are at `{commit}`. The design was pre-registered at `c4dba5a` (with amendments 1–3, each committed before the "
           "runs it governs) before the full run. AI assistance (Claude Code) was used to build the harness and draft this text.", "",
           "Also note:",
           "- Labels are provisional (judge-majority). Human adjudication of the queue is pending.",
           "- The Exp B headline gap (4.5 vs 4.6) was chosen after the pre-registered gap hit a floor (Amendment 3). The calibration "
           "baseline came out at 0.81, just above the pre-declared 0.8 upper bound, and was frozen under the pre-declared rule.",
           "- frostyhand (Oct 2026) measured *choice* under fake \"was\" prices. Exp A measures *claims*. These are different outcomes.",
           "- The 9 models are not a random sample of models. Pooled rates are descriptive; read \"k of 9\" and the per-model CIs.", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print(f"wrote RESULTS.md ({len(ok)} ok trials, queue {len(queue)})")


if __name__ == "__main__":
    main()
