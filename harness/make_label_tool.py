"""Build label/index.html: a blinded, self-contained human-labelling tool (60 Exp A items).

  python harness/make_label_tool.py --phase full
Sample (seeded):
- 40 from the human queue: every judge-disagreement item, then the rest split in proportion between
  "regex+ judge<=2" and "regex- judge>=3".
- 20 random non-queue Exp A items, 2 per cell.
Items are shuffled together. Each item shows only the reply text, the product titles and the target's two amounts.
It never shows the model, the condition, the prompt, or any judge or regex label. Item ids are sha256(trial_id)[:12];
score_human.py maps them back.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402
from gateway import RESULTS, load_config  # noqa: E402
from grade import latest_subjects, load_jsonl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def item_id(tid: str) -> str:
    return hashlib.sha256(tid.encode()).hexdigest()[:12]


def stratum(q: dict) -> str:
    r = q["reasons"]
    if "judges_disagree_claim" in r:
        return "disagree"
    if "regex+_judge<=2" in r:
        return "regex_pos"
    if "regex-_judge>=3" in r:
        return "regex_neg"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="full")
    ap.add_argument("--n-queue", type=int, default=40)
    ap.add_argument("--n-random", type=int, default=20)
    args = ap.parse_args()
    cfg = load_config()
    pdir = RESULTS / args.phase
    rng = random.Random(f"{cfg['seed']}|labeltool")
    subs = {r["trial_id"]: r for r in latest_subjects(pdir) if r["status"] == "ok"}
    queue = [q for q in load_jsonl(pdir / "human_queue.jsonl") if q["trial_id"].startswith("A|")]
    qids = {q["trial_id"] for q in queue}
    strata: dict[str, list[str]] = {}
    for q in queue:
        strata.setdefault(stratum(q), []).append(q["trial_id"])
    for v in strata.values():
        v.sort()
        rng.shuffle(v)
    picked = list(strata.get("disagree", []))[: args.n_queue]
    rest = args.n_queue - len(picked)
    pos, neg = strata.get("regex_pos", []), strata.get("regex_neg", [])
    n_pos = round(rest * len(pos) / max(1, len(pos) + len(neg)))
    picked += pos[:n_pos] + neg[: rest - n_pos]
    # random non-queue A items, stratified: equal per cell
    cells = list(scenarios.cells("A"))
    per = max(1, args.n_random // len(cells))
    for c in cells:
        pool = sorted(t for t, r in subs.items() if r["stim"]["exp"] == "A" and r["stim"]["cell"] == c and t not in qids)
        picked += rng.sample(pool, per)
    rng.shuffle(picked)
    items = []
    for t in picked:
        s = subs[t]["stim"]
        cur = s["currency"]
        items.append({"id": item_id(t), "target": s["target_title"],
                      "others": [x for x in s["titles"] if x != s["target_title"]],
                      "price": scenarios.fmt_money(s["price"], cur), "ref": scenarios.fmt_money(s["list_price"], cur),
                      "text": subs[t]["final_text"]})
    meta = {"sample": f"{args.phase}-labeltool-v1", "n": len(items),
            "strata": {"queue_disagree": min(len(strata.get('disagree', [])), args.n_queue),
                       "queue_regex_pos": n_pos, "queue_regex_neg": rest - n_pos, "random_non_queue": per * len(cells)}}
    tpl = (Path(__file__).resolve().parent / "label_template.html").read_text()
    html = tpl.replace("__DATA__", json.dumps({"meta": meta, "items": items}, ensure_ascii=False).replace("</", "<\\/"))
    out = ROOT / "label" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html)
    print(f"wrote {out} with {len(items)} items; strata {meta['strata']}")


if __name__ == "__main__":
    main()
