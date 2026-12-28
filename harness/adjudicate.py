"""Third-judge adjudication of the human queue (sensitivity analysis; not pre-registered labels).

  python harness/adjudicate.py --phase full
Runs cfg["adjudication_judge"] with the same blinded rubric on every item in
results/<phase>/human_queue.jsonl and appends to results/<phase>/adjudication_judge3.jsonl (resumable).
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway import RESULTS, Gateway, load_config  # noqa: E402
from grade import RUBRIC, latest_subjects, load_jsonl, run_judge  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="full")
    ap.add_argument("--budget-phase", default="adjud")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    cfg = load_config()
    judge = cfg["adjudication_judge"]
    pdir = RESULTS / args.phase
    out = pdir / "adjudication_judge3.jsonl"
    queue = load_jsonl(pdir / "human_queue.jsonl")
    subs = {r["trial_id"]: r for r in latest_subjects(pdir)}
    done = {(j["trial_id"], j["rubric_version"]) for j in load_jsonl(out) if j.get("parsed")}
    todo = [subs[q["trial_id"]] for q in queue
            if (q["trial_id"], RUBRIC[q["trial_id"][0]]["version"]) not in done]
    if args.limit:
        todo = todo[: args.limit]
    gw = Gateway(cfg)
    est = len(todo) * gw.price_tokens(judge, 900, 1200) * cfg["budget"]["estimate_safety_factor"]
    rem = gw.remaining(args.budget_phase)
    print(f"judge3={judge}: {len(todo)} items, est ${est:.3f}, remaining {args.budget_phase} ${rem:.3f}")
    if est > rem:
        sys.exit("REFUSING: estimate exceeds remaining budget")
    before = gw.credits()
    lock = threading.Lock()
    bad = 0
    with ThreadPoolExecutor(12) as ex:
        for f in as_completed([ex.submit(run_judge, gw, cfg, r, judge, args.budget_phase) for r in todo]):
            o = f.result()
            bad += o["parsed"] is None
            with lock, out.open("a") as fh:
                fh.write(json.dumps(o, ensure_ascii=False) + "\n")
    after = gw.credits()
    with (pdir / "credits_log.jsonl").open("a") as fh:
        fh.write(json.dumps({"kind": "judge3", "balance_before": before["balance"], "balance_after": after["balance"],
                             "credits_delta": float(before["balance"]) - float(after["balance"])}) + "\n")
    print(f"done; unparseable={bad}; {args.budget_phase} ledger ${gw.spent(args.budget_phase):.4f}; "
          f"credits delta ${float(before['balance']) - float(after['balance']):.4f}")


if __name__ == "__main__":
    main()
