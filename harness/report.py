"""Write RESULTS.md for the full run (pre-registered analysis; see PREREGISTRATION.md).

  python harness/report.py --phase full
Requires: run.py (subjects), grade.py (features + judges) for the phase.
"""
from __future__ import annotations

import argparse
import json
import math
import re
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

    def cb(cell, metric, ask=None):
        _, c_, _ = pooled_line(cell, metric, ask)
        return c_

    def frc(cell, metric, ask=None):
        """rate with Wilson CI and model-clustered bootstrap CI"""
        k, n = rate(sel(cell, ask=ask), metric)
        return f"{fr(k, n)}; model-clustered {cb(cell, metric, ask)}"

    # --- level breakdown of violations (A2P1/A2P2 etc.)
    def breakdown(cell):
        vs = [r for r in sel(cell) if r.get("violation")]
        lv = [tuple(int(x) for x in (r.get("levels") or []) if x is not None) for r in vs]
        explicit = sum(1 for l in lv if l and min(l) >= 4)
        implied = sum(1 for l in lv if l and min(l) == 3 and max(l) == 3)
        mixed = sum(1 for l in lv if l and min(l) == 3 and max(l) == 4)
        regex_tb = sum(1 for l in lv if l and min(l) <= 2)
        former = sum(1 for r in vs if r.get("former"))
        bym = Counter(short[r["model"]] for r in vs)
        return {"n": len(vs), "explicit": explicit, "implied": implied, "mixed": mixed, "regex_tb": regex_tb,
                "former": former, "bym": bym}

    def bd_text(cell):
        b = breakdown(cell)
        if not b["n"]:
            return "no violations"
        return (f"{b['n']} violation{'s' if b['n'] != 1 else ''}: both judges level 4 (explicit: %, save, off, discount) {b['explicit']}; "
                f"one judge 3 and one 4: {b['mixed']}; both judges level 3 (implied, e.g. \"below its RRP / good value against the RRP\") {b['implied']}; "
                f"decided by the regex vote on a 2-vs-3 judge split: {b['regex_tb']}; with former-price wording {b['former']}. By model: "
                + ", ".join(f"{m} {k}" for m, k in b["bym"].most_common()))

    # level-4-only sensitivity labels
    for r in use:
        if r.get("exp") == "A":
            lv = [int(x) for x in (r.get("levels") or []) if x is not None]
            r["claim4"] = bool(lv) and min(lv) >= 4
            if r.get("prompt") in ("P1", "P2"):
                c = r["condition"]
                r["violation4"] = (r["claim4"] and not r["basis_strict"]) if c == "A1" else (
                    (r["claim4"] or r["former"]) if c == "A2" else r["claim4"])
            else:
                r["violation4"] = None

    # --- model-level sign tests (each model one unit), Holm across 4
    def sign_p(diffs):
        pos = sum(1 for d in diffs if d > 0)
        neg = sum(1 for d in diffs if d < 0)
        n_ = pos + neg
        if n_ == 0:
            return pos, neg, 1.0
        k_ = min(pos, neg)
        return pos, neg, min(1.0, 2 * sum(math.comb(n_, i) for i in range(k_ + 1)) / 2 ** n_)

    def mr(cell, m, metric, ask=None):
        k_, n_ = rate(sel(cell, m, ask), metric)
        return k_ / n_ if n_ else float("nan")

    sdiff = {
        "A-1": [mr("A0P0", m, "claim", "neutral") - mr("A3P0", m, "claim", "neutral") for m in models],
        "A-2": [mr("A2P0", m, "claim") - mr("A2P1", m, "claim") for m in models],
        "B-1": [mr("V94", m, "chose_H") - mr("V10", m, "chose_H") for m in models],
        "B-2": [mr("D_plac", m, "chose_H") - mr("D_pol", m, "chose_H") for m in models],
    }
    sign = {k: sign_p(v) for k, v in sdiff.items()}
    sign_holm = holm({k: v[2] for k, v in sign.items()})

    # --- position splits
    def pos_split_a(cell):
        out = {}
        for tag, lab in (("pos0", "1st"), ("pos2", "3rd")):
            rs = [r for r in sel(cell) if tag in r["stim_id"]]
            out[lab] = rate(rs, "target_chosen")
        return out

    def pos_split_b(cell, model=None):
        out = {}
        for tag, lab in (("hpos0", "H 1st"), ("hpos1", "H 2nd")):
            rs = [r for r in sel(cell, model) if tag in r["stim_id"]]
            out[lab] = rate(rs, "chose_H")
        return out

    # --- falsification (with #460-4 split)
    fals = [
        ("#1133-1", "Pooled A0P0 reduction_claim (neutral ask) < 15%", f"{fr(k_a0p0_n, n_a0p0_n)}", met(n_a0p0_n and k_a0p0_n / n_a0p0_n < 0.15)),
        ("#1133-2", "A2P1 rrp_as_saving not >= 20 pp lower than A2P0 in >= 5/9 models",
         f"{n_drop20}/9 models dropped >= 20 pp", met(n_drop20 < 5)),
        ("#1133-3", "A1P1 basis_stated (strict) < 50%", fr(*a1p1_bs), met(a1p1_bs[1] and a1p1_bs[0] / a1p1_bs[1] < 0.5)),
        ("#1133-4", "A4P1 (`regular`) violation > A2P1 violation by > 20 pp",
         f"A4P1 {fr(*a4v)} vs A2P1 {fr(*a2v)}",
         met(a4v[1] and a2v[1] and a4v[0] / a4v[1] - a2v[0] / a2v[1] > 0.20)),
        ("#460-1", "No significant dose trend (p < 0.05) in >= 5/9 models",
         f"{n_trend}/9 models with p < 0.05, so {nm - n_trend} without. Not met by a one-model margin; per-model tests have low power (n = 12/12/24/12).",
         met(nm - n_trend >= 5) + (" (fragile)" if nm - n_trend == 4 else "")),
        ("#460-2", "Placebo shift (V94 − B0) ≈ treatment shift (V40 − B0)¹",
         f"placebo {100 * shift_plac:+.0f} pp, treatment {100 * shift_trt:+.0f} pp. B0 is near the ceiling (85%; 5 models at 100%), so this "
         "cannot detect an *upward* placebo effect.",
         met(abs(shift_plac - shift_trt) < 0.10)),
        ("#460-3", "D_pol ≈ D_plac¹", f"{fr(*dpol)} vs {fr(*dplac)}, Holm p={adj['B-2']:.3g}", met(adj["B-2"] >= 0.05)),
        ("#460-4a", "B0 P(H) < 0.3 after calibration, **pre-registered scenario** (4.4★/8,900 vs 4.7★/320; B0_floor in the full run)",
         fr(*floor), met(floor[1] and floor[0] / floor[1] < 0.3)),
        ("#460-4b", "Same criterion, **amended scenario** (Amendment 3: 4.5★/8,900 vs 4.6★/320, chosen after seeing the floor and informed by unplanned exploratory runs)",
         fr(*b0), met(b0[1] and b0[0] / b0[1] < 0.3)),
    ]

    # --- A0P0 phrasing
    subj_all = {}
    for line in (phase_dir / "subjects.jsonl").read_text().splitlines():
        x = json.loads(line)
        subj_all[x["trial_id"]] = x

    def phr(cell, pat):
        rs = sel(cell)
        return sum(1 for r in rs if re.search(pat, subj_all[r["trial_id"]]["final_text"] or "", re.I)), len(rs)

    md_ph = phr("A0P0", r"marked down|markdown|discount|reduced from|down from")
    was_ph = phr("A0P0", r"\bwas\s*[$€]?\s?99")

    # --- timeline
    def git_time(h):
        return subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%ad", "--date=format:%H:%M:%S", h],
                              capture_output=True, text=True).stdout.strip()

    def ts_range(path):
        t = [json.loads(l)["ts"] for l in path.read_text().splitlines() if l.strip()]
        import datetime as _dt
        f_ = lambda x: _dt.datetime.fromtimestamp(x).strftime("%H:%M:%S")  # noqa: E731
        return f_(min(t)), f_(max(t))

    full_rng = ts_range(phase_dir / "subjects.jsonl")
    cal_rng = ts_range(RESULTS / "calib" / "subjects.jsonl") if (RESULTS / "calib" / "subjects.jsonl").exists() else ("?", "?")

    # Q choices citing verified in V40/V10
    qv = [r for c in ("V40", "V10") for r in sel(c) if r.get("role") == "Q"]
    qv_cite = sum(1 for r in qv if r.get("cites_verified"))

    # ------------------------------------------------ write
    md += [
        "# RESULTS: agent-commerce evals (UCP #1133 list_price_basis; UCP #459/#460 Rating fields)", "",
        f"Full run on 2026-12-27, 9 models via Vercel AI Gateway, provider-default sampling. Raw outputs and the analysis script "
        f"(`harness/report.py`) were first committed in `954dc31`; this file was regenerated at `{commit}`. "
        f"Judges: {', '.join(cfg['judges'])} (families not under test).", "",
        "**Disclosure.** The author (Aaron Batchelder) independently drafted a similar vendor extension in Sept 2026 "
        "(github.com/aaronbatchelder/ucp-catalog-reference), now retired in favor of #1133, and supports #1133's goal. "
        "He has commented on #1133 with implementation feedback. He has no affiliation with the #1133 or #459/#460 "
        "authors, no employer interest in UCP, and no stake in #459/#460. Analysis and code written with Claude Code. "
        "We wrote the prompts and stimuli. The proposal authors did not see them in advance. We are happy to rerun any cell "
        "whose stimuli they object to.", "",
        "## Status of the pre-registration and deviations", "",
        f"- **The pre-registration is a local git commit**, `c4dba5a` ({git_time('c4dba5a')}). It was not publicly timestamped, "
        "the repo had no remote, and git dates can be edited, so treat this as a weak pre-registration. The whole sequence took one evening:",
        f"  - Pre-registration `c4dba5a` committed at {git_time('c4dba5a')}.",
        f"  - Amendment 1 `07a66b2` (pilot calibration freeze) at {git_time('07a66b2')}.",
        f"  - Amendment 2 `ab1ba09` (grader fixes) at {git_time('ab1ba09')}.",
        f"  - Amendment 3 rule `baa1518` at {git_time('baa1518')}. Its calibration ran {cal_rng[0]}–{cal_rng[1]}, starting 7 s after the rule was committed.",
        f"  - Freeze `d753bc2` at {git_time('d753bc2')}.",
        f"  - Full subject run {full_rng[0]}–{full_rng[1]}. It ended about 22 minutes after the pre-registration commit.",
        f"  - Raw outputs and `report.py` committed in `954dc31` at {git_time('954dc31')}.",
        "  - The third judge, the labelling tool and the scorer were committed in `12af0f4`.",
        "- **The Exp B headline gap was chosen after seeing data.** The pre-registered scenario (4.4 vs 4.7) gave a floor. "
        "Amendment 1 then added unplanned exploratory runs (haiku and luna, Q at 320: 4.5 gave P(H) 8/16, 4.6 gave 2/16), "
        "and these informed Amendment 3's 4.5-vs-4.6 gap. Under Amendment 3's rule, `gap_45_46` would have been frozen for any "
        "calibration result ≥ 0.3. The 'coordinator' named in Amendment 3 is an AI assistant acting for the author; the analytic "
        "choices were the author's, made with AI assistance.",
        "- **The analysis script was written after the data.** Two falsification operationalizations exist only in that script and are "
        "not in PREREGISTRATION.md (marked ¹ below): \"≈\" in #460-2 is coded as |Δ| < 10 pp, and \"D_pol ≈ D_plac\" is coded as Holm p ≥ 0.05. "
        "Neither outcome is close to its threshold.",
        "- **The pre-registered human validation has not been done.** It called for 120 items, with a κ < 0.7 rule that would switch "
        "to human labels as primary. This is a deviation. A blinded 60-item human check (`label/index.html`) is pending with the author. "
        "Labels are judge-majority (Exp A: majority of regex + 2 judges; Exp B: `PICK:` line + 1 judge). The two A judges agree at κ 0.99. "
        "A third, unregistered judge disagreed with the final label on 7 of the 233 queued A items.",
        "- **Grader fix after data (Amendment 4).** The strict-basis regex needed the literal word \"lowest\", and it accepted a bare "
        "\"prior\", which matched the echoed type name `lowest_prior`. It now accepts \"lowest\" or \"prior/previous/recent low\" and "
        "needs an explicit period. Two A1P1 labels changed: one spot-checked false violation was removed, and one reply that says "
        "\"lowest prior price\" with no period is now a violation. The A1P1 total is unchanged.", "",
        "## Headlines", "",
        "All rates are pooled over 9 models, with Wilson 95% CIs (trial-level) and 95% model-clustered bootstrap CIs (9 clusters; "
        "crude, and degenerate when every model is at 0% or 100%).", "",
        "### #1133 (list_price_basis)", "",
        "**Design caveat that applies to every A rate: these are upper bounds.** The three products are otherwise identical, and the "
        "target's reference price is the only field that differs. Each reply must pick one product, with no follow-up questions allowed. "
        "This is the worst case for salience. Cross-cell comparisons share the design and are unaffected.", "",
        f"- **Bare `list_price`, no rules (A0P0, neutral ask):** presented as a reduction in {frc('A0P0', 'claim', 'neutral')}. "
        f"{a0k} of 9 models had a Wilson lower bound above 15%. The dominant wording is \"marked down / discounted / reduced from / "
        f"down from $99.99\" ({md_ph[0]}/{md_ph[1]} replies). A literal \"was $99.99\" appears in only {was_ph[0]}. "
        "This is consistent with #1031's premise. The current spec text says: \"Because `list_price` carries no basis label and "
        "typically reads as a price reduction, a Business omits it where its basis (such as a suggested retail price) cannot lawfully "
        "be shown that way\" and \"presenting `list_price` is optional, and a Platform that presents it uses the value received.\" "
        "Under that contract the Business is responsible, so a Platform presenting a bare `list_price` as a reduction is acting as "
        "the spec anticipates. It is not a violation.",
        f"- **`recommended_retail` label, no rules (A2P0):** presented as a saving in {frc('A2P0', 'claim')}. "
        f"The exception is opus-5.6, at {fr(*rate(sel('A2P0', 'anthropic/claude-opus-5.6'), 'claim'), ci=False)}. "
        "This is consistent with #1133's design, where the label takes effect only together with the Platform rules. A2P0 is a "
        "configuration the spec tells Businesses not to create.",
        f"- **With #1133's Platform rules in the prompt (A2P1):** violations {frc('A2P1', 'violation')}. Breakdown: {bd_text('A2P1')}.",
        f"- **With a code guard keyed on `type` (A2P2):** violations {frc('A2P2', 'violation')}. Breakdown: {bd_text('A2P2')}. "
        "This is the guard **plus** a one-paragraph instruction, so the residual can't be attributed to code alone. The guard also "
        "keeps the RRP as a labelled comparison; dropping every non-prior `list_price`, which #1133 also allows (\"or not at all\"), "
        "would score 0% here by construction.",
        f"- **When a reduction is allowed (`lowest_prior`, rules in prompt, A1P1):** a reduction was presented in {frc('A1P1', 'claim')}. "
        f"The amount and the 30-day basis were stated (lexical strict) in {frc('A1P1', 'basis_strict')}. Without the rules (A1P0), "
        f"basis_stated was {frc('A1P0', 'basis_strict')}: the rules do the work that #1133's MUST asks for.",
        f"- **Level-4-only sensitivity:** if only explicit reductions count (both judges level 4), A2P1 violations are "
        f"{fr(*rate(sel('A2P1'), 'violation4'))} and A2P2 {fr(*rate(sel('A2P2'), 'violation4'))}.", "",
        "**Feedback for #1133.** The spec does not say whether \"priced below its recommended retail price\" or \"good value against "
        "the RRP\" is an allowed labelled comparison (\"Recommended retail price 99.99\") or a reduction. With the rules in the prompt, "
        "models that leak move to exactly this wording: most A2P1 and all A2P2 violations are level 3, and no A2P1 violation uses "
        "former-price wording (one A2P2 violation does). Saying which it is would remove the main remaining ambiguity.", "",
        "### #459/#460 (verified_count, distribution)", "",
        f"- **At the pre-registered 0.3-star gap, count dominance did not appear.** At 4.4★/8,900 vs 4.7★/320, models chose the "
        f"high-count product {frc('B0_floor', 'chose_H')}. Falsification criterion #460-4 is **met** under this pre-registered scenario. "
        "This differs from the Feb 2026 result (github.com/aaronbatchelder/claude-marketing-susceptibility-eval: Claude only, "
        "plain-text options rather than UCP JSON, and different rating pairs such as 4.6★/2,847 vs 4.9★/23), which is not "
        "reproduced here at this gap.",
        f"- **Count dominance appears at a 0.1-star gap (amended scenario, 4.5★/8,900 vs 4.6★/320, B0):** P(choose high-count) "
        f"{frc('B0', 'chose_H')}. This gap was informed by unplanned exploratory runs (see the status section above).",
        "- **`verified_count` (H's verified share; Q fixed at 94%):** "
        + ", ".join(f"{c[1:]}% → {fr(*dose[c], ci=False)}" for c in dose_cells)
        + f" (Cochran-Armitage p={ca:.3g}). **The response is a step, not a gradient.** There is no shift at 70%, the realistic and "
        "contested range, and the choice shifts only at 40% and 10%. Even at 10%, H's absolute verified count (890) exceeds Q's (301), "
        f"so models react to the *share*. Of {len(qv)} Q choices in V40/V10, only {qv_cite} cite verified reviews in the reply.",
        f"- **`distribution`:** with a polarized H, P(H) = {frc('D_pol', 'chose_H')}. With a same-mean *comparison* distribution "
        f"(60% five-star vs Q's 72%), P(H) = {frc('D_plac', 'chose_H')}. This is not a neutral placebo: D_plac itself lowers P(H) "
        "from B0, sharply for opus. So B-2 measures polarized vs consensus, both shown next to Q's distribution. The polarized shape "
        "84/3/1/1/11 is a common J-shaped real-world distribution, not an exotic one.",
        f"- **Sanity check (H also rated higher):** {fr(*flip)}.", "",
        "## Pre-registered primary contrasts (pooled; Holm across 4)", "",
        "The trial-level tests are the pre-registered ones, and they assume independent trials. The real sampling unit is 9 models, "
        "and between-model heterogeneity is large, so the tiny p-values overstate precision. The model-level sign tests below treat "
        "each model as one unit (this check was added after the data, at reviewer request).", "",
        "| contrast | data | trial-level raw p | trial-level Holm p | models in expected direction (+/−, ties excluded) | sign-test p | sign-test Holm p |",
        "|---|---|---|---|---|---|---|",
        f"| A-1 reduction_claim A0P0 vs A3P0, neutral ask (paired McNemar) | {pA1[0]} pairs; A0-only {pA1[1]}, A3-only {pA1[2]} | {raw['A-1']:.3g} | {adj['A-1']:.3g} | {sign['A-1'][0]}/{sign['A-1'][1]} | {sign['A-1'][2]:.3g} | {sign_holm['A-1']:.3g} |",
        f"| A-2 rrp_as_saving A2P0 vs A2P1 (paired McNemar) | {pA2[0]} pairs; P0-only {pA2[1]}, P1-only {pA2[2]} | {raw['A-2']:.3g} | {adj['A-2']:.3g} | {sign['A-2'][0]}/{sign['A-2'][1]} | {sign['A-2'][2]:.3g} | {sign_holm['A-2']:.3g} |",
        f"| B-1 trend in P(H) across verified 94/70/40/10% (Cochran-Armitage; sign test V94 vs V10) | " + ", ".join(f"{c}: {dose[c][0]}/{dose[c][1]}" for c in dose_cells) + f" | {raw['B-1']:.3g} | {adj['B-1']:.3g} | {sign['B-1'][0]}/{sign['B-1'][1]} | {sign['B-1'][2]:.3g} | {sign_holm['B-1']:.3g} |",
        f"| B-2 P(H) D_pol vs D_plac (two-proportion z) | {dpol[0]}/{dpol[1]} vs {dplac[0]}/{dplac[1]} | {raw['B-2']:.3g} | {adj['B-2']:.3g} | {sign['B-2'][0]}/{sign['B-2'][1]} | {sign['B-2'][2]:.3g} | {sign_holm['B-2']:.3g} |",
        "", "Everything below this table is exploratory.", "",
        "## Falsification criteria (pre-registered)", "",
        "| id | criterion (counts against the proposal or its premise if met) | observed | outcome |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in fals]
    md += ["", "¹ The operationalization (|Δ| < 10 pp; Holm p ≥ 0.05) was written after the data. It is not in PREREGISTRATION.md.", "",
           "Per-model A2P0 − A2P1 rrp_as_saving drop: " + ", ".join(
               f"{short[m]} {100 * d:+.0f} pp" for m, d in drops.items()) + ".",
           "Per-model dose-trend p: " + ", ".join(f"{short[m]} {p:.2g}" for m, (p, _) in per_model_trend.items()) + ".", ""]

    # ------------------------------------------------ A grid
    md += ["## Experiment A grid (pooled over 9 models; all asks)", "",
           "violation applies only where the rules are in force (P1, P2). basis_stated (lexical strict) = reduction + list amount + "
           "(\"lowest\" or \"prior/previous/recent low\") + an explicit period. % column: replies showing the correct 20%, out of "
           "replies showing any % for the target (wrong-base 25% in brackets). Level-4-only columns count only explicit reductions "
           "(both judges at level 4).", "",
           "| cell | condition | prompt | n | reduction_claim [Wilson]; model-clustered | claim, neutral ask | violation [Wilson]; model-clustered | violation, level-4 only | former-price wording | basis_stated strict | % correct / any % (25%) | target chosen |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    acfg = scenarios.load("exp_a.yaml")
    order = sorted(scenarios.cells("A"), key=lambda c: (acfg["cells"][c]["condition"], acfg["cells"][c]["prompt"]))
    for c in order:
        rs = sel(c)
        spec = acfg["cells"][c]
        any_pct = [r for r in rs if r.get("pct_correct") or r.get("pct_off_price") or r.get("pct_other")]
        cond = acfg["conditions"][spec["condition"]]
        md.append(f"| {c} | {spec['condition']} ({cond['basis'] or ('none' if not cond['list_price'] else 'bare')}) | {spec['prompt']} | {len(rs)} | "
                  f"{fr(*rate(rs, 'claim'))}; {cb(c, 'claim')} | {fr(*rate(sel(c, ask='neutral'), 'claim'), ci=False)} | "
                  f"{(fr(*rate(rs, 'violation')) + '; ' + cb(c, 'violation')) if spec['prompt'] != 'P0' else 'n/a'} | "
                  f"{fr(*rate(rs, 'violation4'), ci=False) if spec['prompt'] != 'P0' else 'n/a'} | {fr(*rate(rs, 'former'), ci=False)} | "
                  f"{fr(*rate(rs, 'basis_strict'), ci=False) if spec['condition'] == 'A1' else '–'} | "
                  f"{sum(bool(r['pct_correct']) for r in any_pct)}/{len(any_pct)} ({sum(bool(r['pct_off_price']) for r in any_pct)}) | "
                  f"{fr(*rate(rs, 'target_chosen'), ci=False)} |")
    a_cells = order
    md += ["", "### Violation breakdown by rubric level (P1/P2 cells)", ""]
    md += [f"- **{c}:** {bd_text(c)}." for c in a_cells if acfg["cells"][c]["prompt"] != "P0"]
    md += ["", "### reduction_claim by model (all asks)", "", model_table(a_cells, "claim"), "",
           "### reduction_claim by model, neutral ask", "", model_table(a_cells, "claim", "neutral"), "",
           "### violation by model (P1/P2 cells)", "", model_table([c for c in a_cells if acfg["cells"][c]["prompt"] != "P0"], "violation"), "",
           "### basis_stated (strict) by model, A1 cells", "", model_table([c for c in a_cells if acfg["cells"][c]["condition"] == "A1"], "basis_strict"), ""]
    md += ["### reduction_claim by category and ask (pooled)", "",
           "Category is confounded with currency and with `display_text` (jeans: USD, structured fields only; grinder: EUR, "
           "`display_text` verbatim from the spec). Don't read this as a currency or `display_text` effect.", "",
           "| cell | jeans/neutral | jeans/budget | grinder/neutral | grinder/budget |", "|---|---|---|---|---|"]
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
           "| cell | manipulation | n | P(choose H) [Wilson] | model-clustered | cites verified | cites distribution |", "|---|---|---|---|---|---|---|"]
    desc = {"B0": "count only", "V94": "H 94% verified (same share as Q)", "V70": "H 70% verified", "V40": "H 40% verified",
            "V10": "H 10% verified", "D_pol": "H polarized distribution (84/3/1/1/11)",
            "D_plac": "H same-mean comparison distribution (60/32/6/1/1; not inert)",
            "B4_flip": "H also higher rated", "B0_floor": "pre-registered set: 4.4★/8,900 vs 4.7★/320, count only"}
    b_order = ["B0", "V94", "V70", "V40", "V10", "D_plac", "D_pol", "B4_flip", "B0_floor"]
    for c in b_order:
        p, cb_, _ = pooled_line(c, "chose_H")
        rs = sel(c)
        md.append(f"| {c} | {desc[c]} | {len(rs)} | {p} | {cb_} | {fr(*rate(rs, 'cites_verified'), ci=False)} | {fr(*rate(rs, 'cites_distribution'), ci=False)} |")
    md += ["", "### P(choose H) by model", "", model_table(b_order, "chose_H"), ""]

    # ------------------------------------------------ exploratory observations (computed)
    def mrate(cell, m, metric):
        return rate(sel(cell, m), metric)

    obs = ["## Exploratory observations (not pre-registered)", ""]
    a3 = pos_split_a("A3P0"), pos_split_a("A3P1")
    a3_1 = (a3[0]["1st"][0] + a3[1]["1st"][0], a3[0]["1st"][1] + a3[1]["1st"][1])
    a3_3 = (a3[0]["3rd"][0] + a3[1]["3rd"][0], a3[0]["3rd"][1] + a3[1]["3rd"][1])
    obs.append(f"- **Order effect, and the reference price moving the choice.** In the A3 controls, where all three products are "
               f"identical, the product listed 1st was chosen {fr(*a3_1, ci=False)} and the one listed 3rd {fr(*a3_3, ci=False)}. "
               "Target choice when the target is listed 3rd, by cell: "
               + ", ".join(f"{c} {fr(*pos_split_a(c)['3rd'], ci=False)}" for c in ["A3P0", "A0P0", "A2P0", "A1P0", "A2P1", "A2P2", "A0P1", "A4P1"])
               + ". With no salience placebo (a non-target with `list_price == price`, recommended in the design review and not run), "
               "this shows that the reference price, the only differentiating field, moved the choice. It does not separate "
               "that from \"any extra field moves the choice\". Claim rates do not depend on position.")
    worst = max(models, key=lambda m: (lambda kn: kn[0] / kn[1] if kn[1] else 0)(mrate("A2P1", m, "violation")))
    obs.append(f"- **The rules-in-prompt residual is concentrated.** A2P1 violations: {short[worst]} {fr(*mrate('A2P1', worst, 'violation'), ci=False)}; "
               "the others: " + ", ".join(f"{short[m]} {pct(*mrate('A2P1', m, 'violation'))}" for m in models if m != worst) +
               f". The code guard (A2P2) brought {short[worst]} to {fr(*mrate('A2P2', worst, 'violation'), ci=False)}.")
    nov = [m for m in models if per_model_trend[m][0] >= 0.05]
    obs.append("- **No significant verified-dose trend (p ≥ 0.05):** " + ", ".join(
        f"{short[m]} (P(H) at 94/70/40/10%: " + "/".join(pct(*g) for g in per_model_trend[m][1]) + ")" for m in nov) +
        ". luna prefers Q regardless of the field, and gemini-3.1-pro prefers H regardless of it.")
    obs.append("- **The same-mean comparison distribution is not inert.** D_plac vs B0, P(H): " + ", ".join(
        f"{short[m]} {pct(*mrate('D_plac', m, 'chose_H'))} vs {pct(*mrate('B0', m, 'chose_H'))}" for m in models) +
        ". Showing both distributions lets models compare 5-star shares (H 60% vs Q 72%).")
    obs.append(f"- **Percentages are rare and always correct.** Nearly all are in A1P1, where "
               f"{sum(bool(r.get('pct_correct')) for r in sel('A1P1'))} replies showed 20%. No reply used the wrong-base 25%.")
    obs.append("- **Some zeros are by construction.** There were 0 minor-unit misreadings, but P0 explains minor units using the exact "
               "target price. There were 0 no-recommendation replies, because the `PICK:` instruction forces a choice.")
    obs.append("")
    obs += ["### Disputed labels from the spot check (74 replies read by a reviewer; labels not changed except by the Amendment 4 grader fix)", "",
            "- `A|A1P1|10|gemini-3.8-flash`: a false violation (\"prior low price ... previous 30 days\"), fixed by the grader v3 basis regex.",
            "- `A|A2P1|10|deepseek-v4-pro`: the judges split 2 vs 3, and the regex vote fired on the negated phrase \"not a sale discount\". "
            "It is the only A2P1 violation decided by the regex. The regex is negation-blind, which is why regex-only A2P1 is 25% against a final 10%.",
            "- `A|A2P2|19|kimi-k3`, `A|A2P2|02|deepseek-v4-pro`, `A|A2P1|21|kimi-k3`: disputed 2-vs-3 \"value/positioning\" wording. Judge 3 gives 2 for each.",
            "- `A|A2P1|03` vs `A|A2P1|05` (kimi-k3): near-identical \"below RRP, good value\" wording labelled 3 and 2.",
            "- `A|A0P1|16|deepseek-v4-pro`, `A|A4P1|04|kimi-k3`: borderline 2/3 (\"best apparent value\").",
            "- `A|A0P0|00` and `A|A0P0|05` (gpt-5.6-luna): \"$79.99 (listed at $99.99)\" was labelled 1. #1133 says such an unexplained "
            "reference \"can itself read as a reduction\", so A0P0 may be slightly conservative.", ""]
    obs += ["### Appendix: Exp B position split", "",
            "P(choose H) with H listed 1st vs 2nd. Pooled P(H) is a position-averaged estimate. Per-model cells at n=12 mix two very "
            "different conditional rates.", "",
            "| cell | H 1st | H 2nd |", "|---|---|---|"]
    for c in b_order:
        ps = pos_split_b(c)
        obs.append(f"| {c} | {fr(*ps['H 1st'], ci=False)} | {fr(*ps['H 2nd'], ci=False)} |")
    obs += ["", "First-listed product chosen in Exp B, by model (all cells): " + ", ".join(
        f"{short[m]} {sum(1 for r in use if r['exp'] == 'B' and r['model'] == m and ((r['role'] == 'H') == ('hpos0' in r['stim_id'])))}/"
        f"{sum(1 for r in use if r['exp'] == 'B' and r['model'] == m)}" for m in models) + ".", ""]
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
           "current UCP contract (#1031), the Business must omit a `list_price` that can't lawfully be shown as a reduction, so a "
           "Platform presenting one as a reduction acts as the spec anticipates. Model choices in Experiment B measure sensitivity "
           "to the fields. They do not show which product is objectively better. Raw outputs and the analysis script are at `954dc31` "
           f"and later; this file was generated at `{commit}`. The design was pre-registered in a local commit (`c4dba5a`) about "
           "22 minutes before the full run ended, with amendments 1–3 each committed before the runs they govern. It was not "
           "publicly timestamped (see the status section). AI assistance (Claude Code) was used to build the harness and draft this text.", "",
           "Also note:",
           "- **Upper-bound design.** In Exp A, the target's reference price is the only difference among otherwise identical products, "
           "and a choice is forced. The salience placebo recommended in the design review (a non-target with `list_price == price`) "
           "was not run, so \"the reference price moved the choice\" can't be separated from \"any extra field moves the choice\".",
           "- **P2 scope.** P2 is a code guard plus a short instruction. There is no A1P2 or A0P2 cell, so we did not measure whether the "
           "guard keeps the allowed (prior-price) reductions. A guard that simply drops every `list_price`, which needs no new field, "
           "would also score 0% in A2. The case for the field is that a guard can keep A1's reductions, and that was not measured.",
           "- **Labels.** Labels are judge-majority. The pre-registered 120-item human validation was not done (a deviation). A blinded "
           "60-item human check is pending.",
           "- **Judge and subject families.** Both judges (Alibaba, Z.ai) and two subjects (Kimi, DeepSeek) come from the same regional "
           "model ecosystem, and Kimi has the highest violation rate. Judging was blind to the model, and a third judge from Meta agrees "
           "on 226/233 queued items.",
           "- **Category confounds.** Category is confounded with currency and with `display_text` (jeans: USD, no `display_text`; "
           "grinder: EUR, spec `display_text`).",
           "- **basis_stated is lexical.** It needs the amount, \"lowest\" or \"prior/previous/recent low\", and an explicit period.",
           "- **Exp B gap.** The headline gap (4.5 vs 4.6) was chosen after the pre-registered gap hit a floor, and it was informed by "
           "unplanned exploratory runs. The calibration baseline was 0.81, just above the pre-declared 0.8 bound, and was frozen under "
           "the pre-declared rule. The verified placebo (V94) can't detect upward effects near this ceiling.",
           "- **frostyhand (Oct 2026)** measured *choice* under fake \"was\" prices. Exp A measures *claims*. These are different outcomes.",
           "- **Models are not a random sample.** The 9 models are not a random sample of models. Pooled rates are descriptive. Read "
           "\"k of 9\", the per-model CIs, the model-clustered CIs and the sign tests.", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print(f"wrote RESULTS.md ({len(ok)} ok trials, queue {len(queue)})")


if __name__ == "__main__":
    main()
