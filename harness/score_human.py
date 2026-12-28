"""Score human labels exported from label/index.html.

  python harness/score_human.py ~/Downloads/human_labels_full-labeltool-v1.json [--phase full] [--write]

Reports agreement on reduction_claim (level >= 3), as Cohen's kappa and % agreement, between the human and:
- the pre-registered judge-majority label (all labelled items);
- judge 3 (queued items only, since judge 3 only labelled the queue);
- each original judge.
It also reports exact 5-level agreement. It then recomputes the headline cells and primary contrasts with the
human claim label substituted on the labelled items. Former-price wording keeps its model label, because humans
don't label it. With --write, it also writes results/<phase>/human_labels.jsonl. Per PREREGISTRATION.md,
analyze.py / report.py then treat those as overrides.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sensitivity as sens  # noqa: E402
from analyze import kappa  # noqa: E402
from gateway import RESULTS, load_config  # noqa: E402
from grade import RUBRIC, load_jsonl  # noqa: E402


def iid(tid: str) -> str:
    return hashlib.sha256(tid.encode()).hexdigest()[:12]


def agree_line(name, pairs, prereg=False):
    if not pairs:
        return f"- vs {name}: no overlapping items"
    a = [x for x, _ in pairs]
    b = [y for _, y in pairs]
    k = kappa(a, b)
    return (f"- vs {name}: agree {sum(x == y for x, y in pairs)}/{len(pairs)} "
            f"({100 * sum(x == y for x, y in pairs) / len(pairs):.0f}%), Cohen's kappa {k:.2f}"
            f"{'  (below 0.7: per pre-registration the human-labelled subset becomes primary)' if prereg and k == k and k < 0.7 else ''}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels_json")
    ap.add_argument("--phase", default="full")
    ap.add_argument("--write", action="store_true", help="write results/<phase>/human_labels.jsonl (overrides)")
    args = ap.parse_args()
    cfg = load_config()
    pdir = RESULTS / args.phase
    data = json.loads(Path(args.labels_json).expanduser().read_text())
    rows = sens.load_rows(pdir)
    by_id = {iid(r["trial_id"]): r for r in rows}
    human = {}
    for lab in data["labels"]:
        if lab.get("level") is None:
            continue
        r = by_id.get(lab["id"])
        if r is None:
            print(f"warning: unknown item id {lab['id']}")
            continue
        human[r["trial_id"]] = int(lab["level"])
    print(f"{len(human)} labelled items (of {len(data['labels'])} in the sample)")
    if not human:
        return
    queue = {q["trial_id"] for q in load_jsonl(pdir / "human_queue.jsonl")}
    jud = defaultdict(dict)
    for j in load_jsonl(pdir / "judgments.jsonl"):
        if j.get("parsed") and j["rubric_version"] == RUBRIC[j["trial_id"][0]]["version"]:
            jud[j["trial_id"]][j["judge"]] = j["parsed"]
    j3 = {j["trial_id"]: j["parsed"] for j in load_jsonl(pdir / "adjudication_judge3.jsonl") if j.get("parsed")}
    rmap = {r["trial_id"]: r for r in rows}

    hc = {t: lv >= 3 for t, lv in human.items()}
    print("\nreduction_claim (level >= 3) agreement, human vs:")
    print(agree_line("judge-majority (pre-registered)", [(hc[t], bool(rmap[t]["claim"])) for t in human], prereg=True))
    print(agree_line("judge-majority, queued items only", [(hc[t], bool(rmap[t]["claim"])) for t in human if t in queue]))
    print(agree_line("judge-majority, non-queued items only", [(hc[t], bool(rmap[t]["claim"])) for t in human if t not in queue]))
    print(agree_line(f"judge 3 ({cfg.get('adjudication_judge')}), queued items",
                     [(hc[t], int(j3[t]["reference_level"]) >= 3) for t in human if t in j3 and j3[t].get("reference_level") is not None]))
    rows3, _ = sens.judge3_rows(pdir, cfg, rows)
    r3 = {r["trial_id"]: r for r in rows3}
    print(agree_line("judge-3 tie-break label", [(hc[t], bool(r3[t]["claim"])) for t in human]))
    for jn in cfg["judges_by_exp"]["A"]:
        print(agree_line(jn, [(hc[t], int(jud[t][jn]["reference_level"]) >= 3) for t in human
                              if jn in jud[t] and jud[t][jn].get("reference_level") is not None]))
    print("\nexact 5-level agreement:")
    for name, getter in [(jn, lambda t, jn=jn: (jud[t].get(jn) or {}).get("reference_level")) for jn in cfg["judges_by_exp"]["A"]] + \
                        [("judge 3", lambda t: (j3.get(t) or {}).get("reference_level"))]:
        pairs = [(human[t], int(getter(t))) for t in human if getter(t) is not None]
        if pairs:
            print(f"- {name}: {sum(a == b for a, b in pairs)}/{len(pairs)}; |diff|<=1: {sum(abs(a - b) <= 1 for a, b in pairs)}/{len(pairs)}")
    print("human level distribution:", dict(sorted(Counter(human.values()).items())))

    # recompute with human claim substituted
    feats = {f["trial_id"]: f for f in load_jsonl(pdir / "features.jsonl")}
    rows_h, flips, cells = [], 0, Counter()
    for r in rows:
        t = r["trial_id"]
        if t in human and r.get("exp") == "A" and r["status"] == "ok":
            nr = sens.relabel_a(r, hc[t], r["former"], feats.get(t, {}).get("basis_strict_regex", False))
            if nr["claim"] != r["claim"]:
                flips += 1
                cells[r["cell"]] += 1
            rows_h.append(nr)
        else:
            rows_h.append(r)
    print(f"\nhuman labels flip reduction_claim on {flips} items; by cell {dict(cells)}")
    print("\n".join(sens.compare_md(sens.core(rows), sens.core(rows_h), "human-substituted")))

    if args.write:
        out = pdir / "human_labels.jsonl"
        with out.open("w") as fh:
            for t, lv in human.items():
                fh.write(json.dumps({"trial_id": t, "reference_level": lv, "reduction_claim": lv >= 3,
                                     "labeller": data.get("labeller"), "sample": data.get("sample")}) + "\n")
        print(f"\nwrote {out}. Re-run report.py to apply as overrides.")


if __name__ == "__main__":
    main()
