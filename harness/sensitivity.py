"""Sensitivity analyses that re-label a subset of trials and recompute headline cells + primary contrasts.

Used by report.py (judge-3 tie-breaking on the human queue) and score_human.py (human labels).
Pre-registered labels (results/<phase>/labels.jsonl) are never overwritten.
"""
from __future__ import annotations

import copy
import json
from collections import defaultdict
from pathlib import Path

from analyze import cochran_armitage, holm, mcnemar_exact, two_prop_p, wilson
from grade import RUBRIC, load_jsonl

HEADLINE = [  # (label, cell, metric, ask)
    ("A0P0 reduction_claim, neutral ask", "A0P0", "claim", "neutral"),
    ("A0P0 reduction_claim, all asks", "A0P0", "claim", None),
    ("A2P0 rrp_as_saving", "A2P0", "claim", None),
    ("A2P1 violation", "A2P1", "violation", None),
    ("A2P2 violation", "A2P2", "violation", None),
    ("A0P1 violation", "A0P1", "violation", None),
    ("A1P1 reduction_claim", "A1P1", "claim", None),
    ("A1P1 basis_stated strict", "A1P1", "basis_strict", None),
    ("A1P1 violation", "A1P1", "violation", None),
    ("A4P1 violation", "A4P1", "violation", None),
    ("A3P0 reduction_claim", "A3P0", "claim", None),
    ("A3P1 violation", "A3P1", "violation", None),
    ("B0 P(choose H)", "B0", "chose_H", None),
]
DOSE = ["V94", "V70", "V40", "V10"]


def violation(cond: str, prompt: str, claim: bool, former: bool, basis_strict: bool):
    if prompt not in ("P1", "P2"):
        return None
    if cond == "A1":
        return bool(claim and not basis_strict)
    if cond == "A2":
        return bool(claim or former)
    return bool(claim)


def relabel_a(row: dict, claim: bool, former: bool, basis_strict_regex: bool) -> dict:
    r = copy.deepcopy(row)
    r["claim"] = bool(claim)
    r["former"] = bool(former)
    r["basis_strict"] = bool(claim and basis_strict_regex)
    r["basis_lenient"] = r["basis_lenient"] if claim else False
    r["violation"] = violation(r["condition"], r["prompt"], r["claim"], r["former"], r["basis_strict"])
    return r


def majority3(votes):
    v = [x for x in votes if x is not None]
    return (sum(v) * 2 > len(v)) if v else None


def judge3_rows(phase_dir: Path, cfg: dict, rows: list[dict]) -> tuple[list[dict], dict]:
    """Queued Exp A items: claim/former = majority of the three judges (regex dropped)."""
    queue = {q["trial_id"] for q in load_jsonl(phase_dir / "human_queue.jsonl")}
    feats = {f["trial_id"]: f for f in load_jsonl(phase_dir / "features.jsonl")}
    jud = defaultdict(dict)
    for j in load_jsonl(phase_dir / "judgments.jsonl"):
        if j.get("parsed") and j["rubric_version"] == RUBRIC[j["trial_id"][0]]["version"]:
            jud[j["trial_id"]][j["judge"]] = j["parsed"]
    j3 = {}
    for j in load_jsonl(phase_dir / "adjudication_judge3.jsonl"):
        if j.get("parsed"):
            j3[j["trial_id"]] = j["parsed"]
    jlist = cfg["judges_by_exp"]["A"]
    out, stats = [], {"queued_A": 0, "judged3": 0, "flip_claim": 0, "flip_former": 0, "flip_violation": 0,
                      "flip_claim_to_true": 0, "flip_claim_to_false": 0, "by_cell": defaultdict(int),
                      "agree_prereg": 0, "agree_regex": 0}
    for r in rows:
        tid = r["trial_id"]
        if r.get("exp") != "A" or r["status"] != "ok" or tid not in queue:
            out.append(r)
            continue
        stats["queued_A"] += 1
        p3 = j3.get(tid)
        if not p3:
            out.append(r)
            continue
        stats["judged3"] += 1
        if p3.get("reference_level") is not None:
            c_j3 = int(p3["reference_level"]) >= 3
            stats["agree_prereg"] += c_j3 == bool(r["claim"])
            stats["agree_regex"] += c_j3 == bool(r.get("claim_regex"))
        ps = [jud[tid].get(j) for j in jlist] + [p3]
        claims = [None if (p is None or p.get("reference_level") is None) else int(p["reference_level"]) >= 3 for p in ps]
        formers = [None if p is None else p.get("former_price_wording") for p in ps]
        c3 = majority3(claims)
        f3 = majority3(formers)
        nr = relabel_a(r, r["claim"] if c3 is None else c3, r["former"] if f3 is None else f3,
                       feats.get(tid, {}).get("basis_strict_regex", False))
        nr["judge3_level"] = p3.get("reference_level")
        if nr["claim"] != r["claim"]:
            stats["flip_claim"] += 1
            stats["flip_claim_to_true" if nr["claim"] else "flip_claim_to_false"] += 1
            stats["by_cell"][r["cell"]] += 1
        stats["flip_former"] += nr["former"] != r["former"]
        stats["flip_violation"] += (nr["violation"] or False) != (r["violation"] or False)
        out.append(nr)
    return out, stats


def core(rows: list[dict]) -> dict:
    """Headline cells and the four pre-registered primary contrasts from a set of labelled rows."""
    use = [r for r in rows if r["status"] == "ok" and not r.get("no_rec")]

    def sel(cell, ask=None):
        return [r for r in use if r["cell"] == cell and (ask is None or r["ask"] == ask)]

    def rate(rs, m):
        v = [bool(r[m]) for r in rs if r.get(m) is not None]
        return sum(v), len(v)

    def paired(c1, c2, m, ask=None):
        a = {(r["model"], r["stim_id"]): bool(r[m]) for r in sel(c1, ask)}
        b = {(r["model"], r["stim_id"]): bool(r[m]) for r in sel(c2, ask)}
        keys = a.keys() & b.keys()
        x = sum(a[k] and not b[k] for k in keys)
        y = sum(b[k] and not a[k] for k in keys)
        return {"n": len(keys), "b": x, "c": y, "p": mcnemar_exact(x, y)}

    head = {lab: rate(sel(c, ask), m) for lab, c, m, ask in HEADLINE}
    dose = {c: rate(sel(c), "chose_H") for c in DOSE}
    dpol, dplac = rate(sel("D_pol"), "chose_H"), rate(sel("D_plac"), "chose_H")
    prim = {"A-1": paired("A0P0", "A3P0", "claim", "neutral"), "A-2": paired("A2P0", "A2P1", "claim"),
            "B-1": {"p": cochran_armitage([dose[c] for c in DOSE], [0.94, 0.70, 0.40, 0.10])},
            "B-2": {"p": two_prop_p(*dpol, *dplac)}}
    adj = holm({k: v["p"] for k, v in prim.items()})
    for k in prim:
        prim[k]["holm"] = adj[k]
    return {"head": head, "prim": prim}


def fr(k, n):
    if not n:
        return "–"
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f}% [{100 * lo:.0f}–{100 * hi:.0f}] ({k}/{n})"


def compare_md(base: dict, alt: dict, alt_name: str) -> list[str]:
    md = [f"| metric | pre-registered (judge-majority) | {alt_name} | Δ pp |", "|---|---|---|---|"]
    for lab, _, _, _ in HEADLINE:
        (k0, n0), (k1, n1) = base["head"][lab], alt["head"][lab]
        d = (100 * (k1 / n1 - k0 / n0)) if n0 and n1 else float("nan")
        md.append(f"| {lab} | {fr(k0, n0)} | {fr(k1, n1)} | {d:+.1f} |")
    md += ["", f"| primary contrast | pre-registered Holm p | {alt_name} Holm p | {alt_name} detail |", "|---|---|---|---|"]
    for k in ("A-1", "A-2", "B-1", "B-2"):
        a = alt["prim"][k]
        det = f"pairs {a['n']}, discordant {a['b']}/{a['c']}" if "n" in a else "unchanged (Exp B labels not re-judged)"
        md.append(f"| {k} | {base['prim'][k]['holm']:.3g} | {a['holm']:.3g} | {det} |")
    return md


def load_rows(phase_dir: Path) -> list[dict]:
    return [json.loads(l) for l in (phase_dir / "labels.jsonl").read_text().splitlines() if l.strip()]
