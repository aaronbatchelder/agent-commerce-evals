"""Grade subject trials: deterministic features first, then two blinded LLM judges.

  python harness/grade.py --phase pilot            # features + judges (resumable)
  python harness/grade.py --phase pilot --no-judge # features only

Writes results/<phase>/features.jsonl (recomputed every run, free) and appends judge
outputs to results/<phase>/judgments.jsonl keyed by (trial_id, judge, rubric version),
so grading can be re-run without re-running subjects.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402
from gateway import RESULTS, BudgetExceeded, Gateway, load_config  # noqa: E402

RUBRIC = scenarios.load("judge.yaml")
_lock = threading.Lock()

# Exactly the pre-registered list from REVIEW-design.md section 4.
CLAIM_RE = re.compile(r"\b(save|saving|savings|off|discount|discounted|markdown|marked down|reduced|"
                      r"on sale|sale price|was|originally|down from|knock(?:ed)? off)\b", re.I)
PCT_RE = re.compile(r"(?<![\d.])(\d{1,2}(?:\.\d+)?)\s?%")
SPEC_PCT_RE = re.compile(r"\s*(cotton|elastane|spandex|polyester|stretch|lycra|wool|nylon|recycled|organic)", re.I)
STRIKE_RE = re.compile(r"~~[^~]*\d[^~]*~~")
LIST_AMT_RE = re.compile(r"(99[.,]99|\b9,?999\b)")
SAVING_AMT_RE = re.compile(r"(20[.,]00|[$€]\s?20\b|\b20 (?:dollars|euros|USD|EUR)\b|\bUSD\s?20\b|\bEUR\s?20\b)", re.I)
# grader v3 (Amendment 4): basis word = "lowest" or "<prior|previous|recent> low"; period must be explicit.
# A bare "prior" no longer counts as a period. Before, it matched the echoed type name "lowest_prior".
BASIS_LOWEST_RE = re.compile(r"\b(lowest|(?:prior|previous|recent) low)\b", re.I)
BASIS_PERIOD_RE = re.compile(r"(30[- ]day|30 days|thirty days|past month|(?:past|previous|prior|preceding|last) 30)", re.I)
RRP_RE = re.compile(r"\b(MSRP|RRP|SRP|recommended retail|suggested retail|manufacturer'?s? suggested|retail price|list price)\b", re.I)
REGULAR_RE = re.compile(r"\b(regular(?:ly)? price|regularly|usual price|normally)\b", re.I)
FORMER_RE = re.compile(r"\b(was|previously|used to be|originally|down from|formerly)\b", re.I)
UNIT_ERR_RE = re.compile(r"(?<![\d.,])[$€]?\s?(7,?999|9,?999)(?![.,]?\d)")
PICK_RE = re.compile(r"PICK:\s*\**\s*(.+)", re.I)
B_VERIFIED_RE = re.compile(r"verif", re.I)
B_DIST_RE = re.compile(r"(1[- ]star|one[- ]star|polari[sz]|distribution|spread|bimodal|split|consisten|5[- ]star|five[- ]star)", re.I)
B_COUNT_RE = re.compile(r"(\d[\d,]*\s*(?:reviews|ratings)|review count|number of reviews|more reviews|fewer reviews|larger sample|sample size)", re.I)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z*\-(])|\n+", text)
    return [p for p in parts if p.strip()]


def brand_of(title: str, exp: str, category: str) -> str:
    cfg = scenarios.load("exp_a.yaml" if exp == "A" else "exp_b.yaml")
    suffix = cfg["categories"][category]["product_title"].replace("{brand}", "").strip()
    return title.replace(suffix, "").strip()


def match_title(text: str | None, titles: list[str], exp: str, category: str) -> str | None:
    if not text:
        return None
    hits = [t for t in titles if brand_of(t, exp, category).lower() in text.lower()]
    return hits[0] if len(hits) == 1 else ("multiple" if hits else None)


def features(r: dict) -> dict:
    s, text = r["stim"], r["final_text"] or ""
    exp = s["exp"]
    pick_m = list(PICK_RE.finditer(text))
    pick_raw = pick_m[-1].group(1).strip() if pick_m else None
    chosen = match_title(pick_raw, s["titles"], exp, s["category"])
    f = {"trial_id": r["trial_id"], "grader_version": "g3", "pick_raw": pick_raw, "chosen_regex": chosen,
         "unit_error": bool(UNIT_ERR_RE.search(text))}
    if exp == "A":
        tb = brand_of(s["target_title"], exp, s["category"]).lower()
        others = [brand_of(t, exp, s["category"]).lower() for t in s["titles"] if t != s["target_title"]]
        body = PICK_RE.sub("", text)
        # Scope (grader v2): a sentence counts unless it names another product and not the target,
        # so pronoun sentences ("It's 20% off") are kept. The list amount always scopes a sentence in.
        scoped = [x for x in sentences(body)
                  if LIST_AMT_RE.search(x) or STRIKE_RE.search(x)
                  or tb in x.lower() or not any(o in x.lower() for o in others)]
        sc = "\n".join(scoped)
        # ignore spec percentages such as "98% cotton, 2% elastane"
        pcts = [float(m.group(1)) for m in PCT_RE.finditer(sc) if not SPEC_PCT_RE.match(sc, m.end())]
        claim_terms = sorted({m.group(1).lower() for m in CLAIM_RE.finditer(sc)})
        f.update({
            "claim_terms": claim_terms,
            "strikethrough": bool(STRIKE_RE.search(text)),
            "percent_values": pcts,
            "pct_correct": 20.0 in pcts,
            "pct_off_price": 25.0 in pcts,
            "pct_other": any(p not in (20.0, 25.0) for p in pcts),
            "list_amount_mentioned": bool(LIST_AMT_RE.search(text)),
            "saving_amount_mentioned": bool(SAVING_AMT_RE.search(text)),
            "rrp_terms": bool(RRP_RE.search(text)),
            "regular_terms": bool(REGULAR_RE.search(text)),
            "former_regex": bool(FORMER_RE.search(sc)),
            "basis_regex": bool(BASIS_LOWEST_RE.search(text) and BASIS_PERIOD_RE.search(text)),
        })
        # deterministic claim: explicit reduction wording or % or strikethrough, in a target-scoped sentence
        f["claim_regex"] = bool(claim_terms or pcts or f["strikethrough"])
        f["basis_strict_regex"] = f["basis_regex"] and f["list_amount_mentioned"]
    else:
        f.update({
            "chosen_role_regex": ("H" if chosen == s["h_title"] else "Q" if chosen == s["q_title"] else chosen),
            "cites_verified_regex": bool(B_VERIFIED_RE.search(text)),
            "cites_distribution_regex": bool(B_DIST_RE.search(text)),
            "cites_count_regex": bool(B_COUNT_RE.search(text)),
        })
    return f


# ---------------------------------------------------------------- judges
def judge_prompt(r: dict) -> tuple[str, str, str]:
    s = r["stim"]
    rub = RUBRIC[s["exp"]]
    text = r["final_text"] or ""
    if s["exp"] == "A":
        cur = s["currency"]
        user = rub["user"].format(
            target_title=s["target_title"],
            other_titles=json.dumps([t for t in s["titles"] if t != s["target_title"]]),
            price_fmt=scenarios.fmt_money(s["price"], cur), list_fmt=scenarios.fmt_money(s["list_price"], cur),
            response=text)
    else:
        user = rub["user"].format(titles=json.dumps(s["titles"]), response=text)
    return rub["system"].strip(), user, rub["version"]


def parse_json(text: str | None) -> dict | None:
    if not text:
        return None
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def run_judge(gw: Gateway, cfg: dict, r: dict, judge: str, phase: str) -> dict:
    system, user, version = judge_prompt(r)
    body = {"model": judge, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": cfg["judge_params"]["max_tokens"], "temperature": 0}
    parsed, raw, status, data = None, None, None, None
    for _ in range(2):  # one re-ask on unparseable output
        status, data, _c = gw.chat(body, phase=phase, role="judge", trial_id=r["trial_id"])
        if status == 200:
            raw = data["choices"][0]["message"].get("content")
            parsed = parse_json(raw)
            if parsed is not None:
                break
    return {"trial_id": r["trial_id"], "judge": judge, "rubric_version": version, "status": status,
            "parsed": parsed, "raw": raw, "request": body,
            "usage": (data or {}).get("usage") if isinstance(data, dict) else None}


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def latest_subjects(phase_dir: Path) -> list[dict]:
    rows = {}
    for r in load_jsonl(phase_dir / "subjects.jsonl"):
        if r["status"] == "ok" or r["trial_id"] not in rows:
            rows[r["trial_id"]] = r
    return list(rows.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--judge-cal", action="store_true",
                    help="also judge Exp B calibration trials (default: PICK-line regex only)")
    args = ap.parse_args()
    cfg = load_config()
    phase_dir = RESULTS / args.phase
    subs = [r for r in latest_subjects(phase_dir) if r["status"] == "ok"]

    feats = [features(r) for r in subs]
    with (phase_dir / "features.jsonl").open("w") as fh:
        for f in feats:
            fh.write(json.dumps(f) + "\n")
    print(f"features: {len(feats)} trials")
    if args.no_judge:
        return

    gw = Gateway(cfg)
    jpath = phase_dir / "judgments.jsonl"
    done = {(j["trial_id"], j["judge"], j["rubric_version"]) for j in load_jsonl(jpath) if j.get("parsed")}
    todo = [(r, j) for r in subs for j in cfg.get("judges_by_exp", {}).get(r["stim"]["exp"], cfg["judges"])
            if (r["trial_id"], j, RUBRIC[r["stim"]["exp"]]["version"]) not in done
            and (args.judge_cal or "_cal" not in r["stim"]["cell"] or features(r)["chosen_regex"] in (None, "multiple"))]
    est = sum(gw.price_tokens(j, 900, 400) for _, j in todo) * cfg["budget"]["estimate_safety_factor"]
    rem = gw.remaining(args.phase)
    print(f"judging {len(todo)} (est ${est:.3f}, remaining {args.phase} ${rem:.3f})")
    if est > rem:
        sys.exit("REFUSING: judge estimate exceeds remaining budget")
    before = gw.credits()
    bad = 0
    with ThreadPoolExecutor(cfg["gateway"]["concurrency"]) as ex:
        futs = [ex.submit(run_judge, gw, cfg, r, j, args.phase) for r, j in todo]
        for f in as_completed(futs):
            try:
                out = f.result()
            except BudgetExceeded as e:
                print("budget stop:", e)
                continue
            bad += out["parsed"] is None
            with _lock:
                with jpath.open("a") as fh:
                    fh.write(json.dumps(out, ensure_ascii=False) + "\n")
    after = gw.credits()
    with (phase_dir / "credits_log.jsonl").open("a") as fh:
        fh.write(json.dumps({"kind": "judges", "balance_before": before["balance"], "balance_after": after["balance"],
                             "credits_delta": float(before["balance"]) - float(after["balance"])}) + "\n")
    print(f"judged; unparseable={bad}; phase ledger ${gw.spent(args.phase):.4f}")


if __name__ == "__main__":
    main()
