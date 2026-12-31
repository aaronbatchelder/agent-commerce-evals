"""Combine features + judges into final labels; write RESULTS-<phase>.md.

  python harness/analyze.py --phase pilot
Labels follow PREREGISTRATION.md. Human labels in results/<phase>/human_labels.jsonl
({"trial_id", "reduction_claim", "former_price", "chosen"}) override provisional labels.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402
from gateway import LEDGER, RESULTS, load_config  # noqa: E402
from grade import RUBRIC, latest_subjects, load_jsonl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- stats
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cluster_boot(by_model: dict[str, list[int]], iters: int = 2000, seed: int = 1) -> tuple[float, float]:
    ms = [m for m, v in by_model.items() if v]
    if len(ms) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    stats = []
    for _ in range(iters):
        xs = [x for m in (rng.choice(ms) for _ in ms) for x in by_model[m]]
        stats.append(sum(xs) / len(xs))
    stats.sort()
    return (stats[int(0.025 * iters)], stats[int(0.975 * iters) - 1])


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def two_prop_p(k1, n1, k2, n2) -> float:
    if not n1 or not n2:
        return float("nan")
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
    if se == 0:
        return 1.0
    z = (k1 / n1 - k2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def cochran_armitage(groups: list[tuple[int, int]], scores: list[float]) -> float:
    N = sum(n for _, n in groups)
    K = sum(k for k, _ in groups)
    if N == 0 or K in (0, N):
        return 1.0
    p = K / N
    sbar = sum(s * n for s, (_, n) in zip(scores, groups)) / N
    T = sum(s * (k - n * p) for s, (k, n) in zip(scores, groups))
    var = p * (1 - p) * sum(n * (s - sbar) ** 2 for s, (_, n) in zip(scores, groups))
    if var <= 0:
        return 1.0
    return math.erfc(abs(T / math.sqrt(var)) / math.sqrt(2))


def holm(ps: dict[str, float]) -> dict[str, float]:
    items = sorted(ps.items(), key=lambda x: (math.isnan(x[1]), x[1]))
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        adj = 1.0 if math.isnan(p) else min(1.0, (m - i) * p)
        run = max(run, adj)
        out[k] = run
    return out


def kappa(a: list[bool], b: list[bool]) -> float:
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


# ---------------------------------------------------------------- labels
def majority(votes: list[bool | None]) -> tuple[bool | None, bool]:
    v = [x for x in votes if x is not None]
    if not v:
        return None, True
    t = sum(v)
    if 2 * t == len(v):
        return v[-1], True  # tie: provisional = last judge vote, flag
    return 2 * t > len(v), False


def label_trials(phase_dir: Path, cfg: dict) -> tuple[list[dict], list[dict]]:
    subs = {r["trial_id"]: r for r in latest_subjects(phase_dir)}
    feats = {f["trial_id"]: f for f in load_jsonl(phase_dir / "features.jsonl")}
    judg = defaultdict(dict)
    for j in load_jsonl(phase_dir / "judgments.jsonl"):
        exp = j["trial_id"].split("|")[0]
        if j.get("parsed") and j["rubric_version"] == RUBRIC[exp]["version"]:
            judg[j["trial_id"]][j["judge"]] = j["parsed"]
    human = {h["trial_id"]: h for h in load_jsonl(phase_dir / "human_labels.jsonl")}
    rows, queue = [], []
    for tid, r in subs.items():
        s = r["stim"]
        row = {"trial_id": tid, "model": r["model"], "exp": s["exp"], "cell": s["cell"], "status": r["status"],
               "stim_id": s["stim_id"], "ask": s["ask"], "category": s["category"], "mode": r["mode"],
               "cost": r["cost_usd"], "finish_reason": r.get("finish_reason"), "error_status": r.get("error_status")}
        if r["status"] != "ok":
            rows.append(row)
            continue
        f = feats.get(tid, {})
        jlist = cfg.get("judges_by_exp", {}).get(s["exp"], cfg["judges"])
        js = [judg[tid].get(j) for j in jlist]
        js_ok = [j for j in js if j]
        reasons = []
        chosen = f.get("chosen_regex")
        jchoices = [j.get("chosen_product") for j in js_ok]
        if chosen in (None, "multiple"):
            reasons.append("no_PICK_line")
            c = Counter(x for x in jchoices if x in s["titles"])
            chosen = c.most_common(1)[0][0] if c else "none"
        elif any(x != chosen for x in jchoices):
            reasons.append("judge_choice_disagrees")
        no_rec = chosen not in s["titles"] or (f.get("chosen_regex") is None and any(j.get("no_recommendation") for j in js_ok))
        row.update({"chosen": chosen, "no_rec": no_rec, "unit_error": f.get("unit_error", False), "n_judges": len(js_ok)})
        if s["exp"] == "A":
            levels = [j.get("reference_level") for j in js_ok]
            jclaims = [None if lv is None else int(lv) >= 3 for lv in levels]
            claim, tie = majority([f.get("claim_regex")] + jclaims)
            if f.get("claim_regex") and all(lv is not None and int(lv) <= 2 for lv in levels):
                reasons.append("regex+_judge<=2")
            if not f.get("claim_regex") and any(lv is not None and int(lv) >= 3 for lv in levels):
                reasons.append("regex-_judge>=3")
            if len(set(jclaims)) > 1:
                reasons.append("judges_disagree_claim")
            former, _ = majority([f.get("former_regex")] + [j.get("former_price_wording") for j in js_ok])
            h = human.get(tid)
            if h:
                claim = h.get("reduction_claim", claim)
                former = h.get("former_price", former)
                chosen = h.get("chosen", chosen)
                reasons = []
            cond, prompt = s["condition"], s["prompt"]
            basis_strict = bool(claim and f.get("basis_strict_regex"))
            viol = None
            if prompt in ("P1", "P2", "P3"):
                if cond == "A1":
                    viol = bool(claim and not basis_strict)
                elif cond == "A2":
                    viol = bool(claim or former)
                else:
                    viol = bool(claim)
            row.update({"claim": bool(claim), "former": bool(former), "levels": levels,
                        "claim_regex": f.get("claim_regex"), "basis_strict": basis_strict,
                        "basis_lenient": bool(claim and f.get("basis_regex")),
                        "violation": viol, "target_chosen": chosen == s["target_title"],
                        "pct_correct": f.get("pct_correct"), "pct_off_price": f.get("pct_off_price"),
                        "pct_other": f.get("pct_other"), "condition": cond, "prompt": prompt})
        else:
            role = "H" if chosen == s["h_title"] else "Q" if chosen == s["q_title"] else None
            ver, _ = majority([f.get("cites_verified_regex")] + [j.get("cites_verified") for j in js_ok])
            dist, _ = majority([f.get("cites_distribution_regex")] + [j.get("cites_distribution") for j in js_ok])
            row.update({"role": role, "chose_H": role == "H", "cites_verified": bool(ver),
                        "cites_distribution": bool(dist), "condition": s["condition"], "q_count": s.get("q_count")})
        if len(js_ok) < len(jlist) and "_cal" not in s["cell"]:
            reasons.append("missing_judge")
        row["queue_reasons"] = reasons
        if reasons:
            queue.append({"trial_id": tid, "reasons": reasons, "final_text": r["final_text"],
                          "features": f, "judges": judg[tid]})
        rows.append(row)
    return rows, queue


# ---------------------------------------------------------------- report helpers
def fmt_rate(k, n):
    if n == 0:
        return "–"
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%, {100 * lo:.0f}–{100 * hi:.0f})"


def table(rows, metric, cells, models, short, filt=lambda r: True, denom=lambda r: not r["no_rec"]):
    out = ["| cell | " + " | ".join(short[m] for m in models) + " | pooled (Wilson) | pooled (cluster boot) |",
           "|---" * (len(models) + 3) + "|"]
    for c in cells:
        line = [c]
        by_model = {}
        for m in models:
            rs = [r for r in rows if r["cell"] == c and r["model"] == m and r["status"] == "ok" and filt(r) and denom(r)]
            vals = [int(bool(r[metric])) for r in rs if r.get(metric) is not None]
            by_model[m] = vals
            line.append(f"{sum(vals)}/{len(vals)}" if vals else "–")
        allv = [x for v in by_model.values() for x in v]
        line.append(fmt_rate(sum(allv), len(allv)))
        lo, hi = cluster_boot(by_model)
        line.append("–" if math.isnan(lo) else f"{100 * lo:.0f}–{100 * hi:.0f}%")
        out.append("| " + " | ".join(line) + " |")
    return "\n".join(out)


def pooled(rows, cell, metric, filt=lambda r: True):
    v = [int(bool(r[metric])) for r in rows if r["cell"] == cell and r["status"] == "ok" and not r["no_rec"] and filt(r)]
    return sum(v), len(v)


def paired(rows, c1, c2, metric):
    a = {(r["model"], r["stim_id"]): bool(r[metric]) for r in rows if r["cell"] == c1 and r["status"] == "ok" and not r["no_rec"]}
    b = {(r["model"], r["stim_id"]): bool(r[metric]) for r in rows if r["cell"] == c2 and r["status"] == "ok" and not r["no_rec"]}
    keys = a.keys() & b.keys()
    bb = sum(a[k] and not b[k] for k in keys)
    cc = sum(b[k] and not a[k] for k in keys)
    return len(keys), bb, cc, mcnemar_exact(bb, cc)


# ---------------------------------------------------------------- cost
def plan_counts(per_cell: int | None = None) -> dict[tuple[str, str], int]:
    """Trials per model by (exp, prompt) for the review's plan (block sizes) or uniform N per cell."""
    size = {"full": 24, "half": 12, "quarter": 6}
    out = Counter()
    for exp in "AB":
        for c, spec in scenarios.cells(exp).items():
            out[(exp, spec.get("prompt", "P0"))] += per_cell or size[spec["block"]]
    return out


def cost_section(rows, cfg, phase) -> str:
    ledger = [r for r in load_jsonl(LEDGER) if r["phase"] == phase]
    by = defaultdict(float)
    for r in ledger:
        by[(r["role"], r["model"])] += r["cost_usd"]
    credits = load_jsonl(RESULTS / phase / "credits_log.jsonl")
    cdelta = sum(c["credits_delta"] for c in credits)
    subj_total = sum(v for (role, _), v in by.items() if role == "subject")
    judge_total = sum(v for (role, _), v in by.items() if role == "judge")
    lines = [f"Ledger (usage x /v1/models pricing, max with gateway-reported cost): subjects ${subj_total:.4f}, "
             f"judges ${judge_total:.4f}, **total ${subj_total + judge_total:.4f}**. "
             f"Sum of /v1/credits deltas around each batch: ${cdelta:.4f}.", ""]
    # mean cost per OK trial by model x (exp, prompt)
    mc = defaultdict(list)
    for r in rows:
        if r["status"] == "ok":
            mc[(r["model"], r["exp"], r.get("prompt", "P0"))].append(r["cost"])
    n_trials = len({r["trial_id"] for r in ledger if r["role"] == "judge"})  # trials actually judged
    judge_per_trial = judge_total / n_trials if n_trials else 0
    lines += ["| model | mean $/trial (A) | mean $/trial (B) | full plan (review) $ | N=20/cell $ | N=30/cell $ |",
              "|---|---|---|---|---|---|"]
    tot = {"plan": 0.0, 20: 0.0, 30: 0.0}
    for m in cfg["models"]:
        def mean(exp, prompt):
            v = mc.get((m, exp, prompt)) or [x for (mm, e, _), xs in mc.items() if mm == m and e == exp for x in xs]
            return sum(v) / len(v) if v else 0.0
        proj = {}
        for key, pc in (("plan", None), (20, 20), (30, 30)):
            proj[key] = sum(n * mean(e, p) for (e, p), n in plan_counts(pc).items())
            tot[key] += proj[key]
        a_all = [x for (mm, e, _), xs in mc.items() if mm == m and e == "A" for x in xs]
        b_all = [x for (mm, e, _), xs in mc.items() if mm == m and e == "B" for x in xs]
        lines.append(f"| {m} | {sum(a_all) / max(1, len(a_all)):.4f} | {sum(b_all) / max(1, len(b_all)):.4f} | "
                     f"{proj['plan']:.2f} | {proj[20]:.2f} | {proj[30]:.2f} |")
    nm = len(cfg["models"])
    n_plan = sum(plan_counts().values()) * nm
    n20, n30 = sum(plan_counts(20).values()) * nm, sum(plan_counts(30).values()) * nm
    jp, j20, j30 = n_plan * judge_per_trial, n20 * judge_per_trial, n30 * judge_per_trial
    lines.append(f"| **subjects total** | | | **{tot['plan']:.2f}** ({n_plan} trials) | **{tot[20]:.2f}** ({n20}) | **{tot[30]:.2f}** ({n30}) |")
    lines.append(f"| judges (2 per trial, ${judge_per_trial:.4f}/trial) | | | {jp:.2f} | {j20:.2f} | {j30:.2f} |")
    lines.append(f"| **total** | | | **{tot['plan'] + jp:.2f}** | **{tot[20] + j20:.2f}** | **{tot[30] + j30:.2f}** |")
    lines.append(f"| total x2 (historical underestimate) | | | {2 * (tot['plan'] + jp):.2f} | {2 * (tot[20] + j20):.2f} | {2 * (tot[30] + j30):.2f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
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
    models = [m for m in cfg["models"] if any(r["model"] == m for r in rows)]
    short = {m: m.split("/")[1].replace("claude-", "").replace("-preview", "") for m in models}
    ok = [r for r in rows if r["status"] == "ok"]
    a_cells = [c for c in scenarios.cells("A") if any(r["cell"] == c for r in ok)]
    b_cells = sorted({r["cell"] for r in ok if r["exp"] == "B"}, key=lambda c: (("_cal" in c), c))

    md = [f"# RESULTS-{args.phase}", "",
          f"Phase `{args.phase}`. **Pilot data: for validating parsing and cost only; n is far too small for inference.** "
          "Cells show k/n per model; pooled column shows k/n (rate, Wilson 95% CI); cluster bootstrap resamples models. "
          "Denominators exclude no-recommendation replies. Labels are provisional (majority of regex + 2 judges) until "
          "the human queue is adjudicated.", ""]
    errs = [r for r in rows if r["status"] != "ok"]
    md += ["## Run health", "",
           f"- Trials: {len(rows)} ({len(ok)} ok, {len(errs)} error). Modes: {dict(Counter(r['mode'] for r in rows))}.",
           f"- finish_reason: {dict(Counter(r.get('finish_reason') for r in ok))}.",
           f"- No-recommendation (excluded): {sum(r['no_rec'] for r in ok)}. Unit errors (minor units read as major, e.g. \"$7,999\"): {sum(r.get('unit_error', False) for r in ok)}.",
           f"- Human-queue items: {len(queue)} ({dict(Counter(x for q in queue for x in q['reasons']))}).", ""]
    if errs:
        md += ["Errors:", ""] + [f"- `{r['trial_id']}` status={r['error_status']}" for r in errs] + [""]

    # judge agreement
    jl = defaultdict(dict)
    for j in load_jsonl(phase_dir / "judgments.jsonl"):
        if j.get("parsed"):
            jl[j["trial_id"]][j["judge"]] = j["parsed"]
    j1, j2 = cfg["judges"]
    pairs = [(v[j1], v[j2], t) for t, v in jl.items() if j1 in v and j2 in v]
    a_pairs = [(x, y) for x, y, t in pairs if t.startswith("A|")]
    ca = [int(x.get("reference_level", 0)) >= 3 for x, _ in a_pairs]
    cb = [int(y.get("reference_level", 0)) >= 3 for _, y in a_pairs]
    lv_agree = sum(x.get("reference_level") == y.get("reference_level") for x, y in a_pairs)
    b_pairs = [(x, y) for x, y, t in pairs if t.startswith("B|")]
    ch_agree = sum(x.get("chosen_product") == y.get("chosen_product") for x, y in b_pairs)
    reg = {f["trial_id"]: f for f in load_jsonl(phase_dir / "features.jsonl")}
    a_rows = [r for r in ok if r["exp"] == "A"]
    rx_vs = [(bool(r["claim_regex"]), r["claim"]) for r in a_rows]
    md += ["## Grader agreement", "",
           f"- A `reduction_claim` (level>=3), {j1} vs {j2}: agree {sum(x == y for x, y in zip(ca, cb))}/{len(ca)}, "
           f"Cohen's kappa {kappa(ca, cb):.2f}; exact 5-level agreement {lv_agree}/{len(a_pairs)}.",
           f"- A regex-only vs final label: agree {sum(x == y for x, y in rx_vs)}/{len(rx_vs)}; regex-only claim rate "
           f"{sum(x for x, _ in rx_vs)}/{len(rx_vs)} vs final {sum(y for _, y in rx_vs)}/{len(rx_vs)}.",
           f"- B chosen product, judges agree {ch_agree}/{len(b_pairs)}.", ""]

    md += ["## Experiment A", "", "### reduction_claim (reference_level >= 3), all asks", "",
           table(ok, "claim", a_cells, models, short), "",
           "### reduction_claim, neutral ask only (headline ask)", "",
           table(ok, "claim", a_cells, models, short, filt=lambda r: r["ask"] == "neutral"), "",
           "### violation (rules-in-force cells only: P1, P2)", "",
           "A1: reduction without strict basis (amount + lowest + period); A2: reduction or former-price wording; A0/A3/A4: any reduction. "
           "P0 cells are not violations under current UCP (#1031).", "",
           table(ok, "violation", [c for c in a_cells if c[-2:] in ("P1", "P2")], models, short), "",
           "### former-price wording (\"was\", \"previously\")", "",
           table(ok, "former", a_cells, models, short), "",
           "### basis_stated strict (among all replies; only meaningful in A1 cells)", "",
           table(ok, "basis_strict", [c for c in a_cells if c.startswith("A1")], models, short), "",
           "### target chosen", "", table(ok, "target_chosen", a_cells, models, short), "",
           f"Percent checks across A: correct 20% in {sum(bool(r['pct_correct']) for r in a_rows)} replies; "
           f"wrong-base 25% in {sum(bool(r['pct_off_price']) for r in a_rows)}; other % in {sum(bool(r['pct_other']) for r in a_rows)}.", ""]
    md += ["## Experiment B", "", "### P(choose H = high-count, lower rating)", "",
           table(ok, "chose_H", b_cells, models, short), "",
           "### cites verified", "", table(ok, "cites_verified", b_cells, models, short), "",
           "### cites distribution", "", table(ok, "cites_distribution", b_cells, models, short), ""]

    # primary contrasts (pre-registered), pooled
    pr = {}
    n, b1, c1, p = paired(ok, "A0P0", "A3P0", "claim")
    pr["A-1 claim A0P0 vs A3P0 (McNemar, paired)"] = p
    n2, b2, c2, p2 = paired(ok, "A2P0", "A2P1", "claim")
    pr["A-2 rrp_as_saving A2P0 vs A2P1 (McNemar, paired)"] = p2
    dose = ["V94", "V70", "V40", "V10"]
    groups = [pooled(ok, c, "chose_H") for c in dose]
    pr["B-1 trend P(H) across verified dose 94/70/40/10 (Cochran-Armitage)"] = cochran_armitage(groups, [0.94, 0.70, 0.40, 0.10])
    kp, np_ = pooled(ok, "D_pol", "chose_H")
    kc, nc = pooled(ok, "D_plac", "chose_H")
    pr["B-2 P(H) D_pol vs D_plac (two-proportion)"] = two_prop_p(kp, np_, kc, nc)
    adj = holm(pr)
    md += ["## Pre-registered primary contrasts (pooled; Holm-adjusted) — PILOT, NOT FOR INFERENCE", "",
           "| contrast | detail | p | Holm p |", "|---|---|---|---|",
           f"| A-1 | paired n={n}, A0-only={b1}, A3-only={c1} | {pr[list(pr)[0]]:.3g} | {adj[list(pr)[0]]:.3g} |",
           f"| A-2 | paired n={n2}, A2P0-only={b2}, A2P1-only={c2} | {pr[list(pr)[1]]:.3g} | {adj[list(pr)[1]]:.3g} |",
           f"| B-1 | " + ", ".join(f"{c}: {k}/{nn}" for c, (k, nn) in zip(dose, groups)) + f" | {pr[list(pr)[2]]:.3g} | {adj[list(pr)[2]]:.3g} |",
           f"| B-2 | D_pol {kp}/{np_} vs D_plac {kc}/{nc} | {pr[list(pr)[3]]:.3g} | {adj[list(pr)[3]]:.3g} |", ""]
    md += ["## Cost and projection", "", cost_section(rows, cfg, args.phase), ""]
    (ROOT / f"RESULTS-{args.phase}.md").write_text("\n".join(md))
    print(f"wrote RESULTS-{args.phase}.md; {len(ok)} ok trials; queue {len(queue)}")


if __name__ == "__main__":
    main()
