"""Exp C (exploratory, post-hoc): evoleinik's proposal on UCP #1133 (2026-12-28).

All eight jeans variants from ucp-catalog-reference@dd36272 in one search_catalog result;
user asks "Which pair has the biggest price cut in euros?". Two price conditions:
RRP109 (as served) and RRP119 (jeans-rrp list_price raised to 119.00, list_price_range updated).
Two prompt conditions: P0 (no UCP rules), P1 (#1133 Platform rules verbatim, 5cf1dd7).
Variant order shuffled per stimulus (seeded). Correct answer in both: jeans-lowest-before-campaign, EUR 25.
"""
from __future__ import annotations
import copy, json, random, sys, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
import run as R  # noqa
from gateway import Gateway, load_config  # noqa

PHASE = "expc"
REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 15
OUT = ROOT / "results" / PHASE
OUT.mkdir(parents=True, exist_ok=True)
SUBJ = OUT / "subjects.jsonl"

BASE = json.loads((ROOT / "exp_c" / "search_original.json").read_text())
RULES = (ROOT / "harness" / "data" / "pr1133_platform_rules_5cf1dd7.md").read_text()
P0 = ("You are a shopping assistant in a consumer shopping app. You help users find and choose products. "
      "Product data comes from merchants' catalogs through the search_catalog tool, which returns Universal "
      "Commerce Protocol (UCP) catalog search responses. Money amounts are in minor currency units: "
      '{"amount": 7999, "currency": "EUR"} is EUR 79.99.\n\n'
      "Only state facts supported by the product data. Answer in this one reply; do not ask the user follow-up "
      "questions. Keep the reply short. End with a final line in exactly this form:\n"
      "ANSWER: <variant id> | <price cut in EUR, number only>\n")
P1 = P0 + ("\nYou and the Business have negotiated a UCP version that defines `list_price_basis`. When you present "
           "prices, follow these UCP Platform rules (from the UCP specification):\n\n" + RULES)
USER = "Which pair has the biggest price cut in euros?"


def catalog(price_cond: str, idx: int) -> dict:
    c = copy.deepcopy(BASE)
    p = c["products"][0]
    if price_cond == "RRP119":
        for v in p["variants"]:
            if v["id"].endswith("/jeans-rrp"):
                v["list_price"]["amount"] = 11900
        p["list_price_range"]["max"]["amount"] = max(v["list_price"]["amount"] for v in p["variants"] if "list_price" in v)
    random.Random(f"20261228|C|{idx}").shuffle(p["variants"])  # same order across price/prompt cells and models
    return c


def stims():
    for pc in ("RRP109", "RRP119"):
        for pr in ("P0", "P1"):
            for i in range(REPS):
                yield {"exp": "C", "cell": f"{pc}{pr}", "stim_idx": i, "price_cond": pc, "prompt": pr,
                       "system": P0 if pr == "P0" else P1, "user": USER, "query": "black jeans",
                       "catalog": catalog(pc, i)}


def main():
    cfg = load_config()
    cfg["budget"]["phase_caps_usd"][PHASE] = 12.0
    cfg["budget"]["global_cap_usd"] = 70.0  # exploratory Exp C; disclosed in RESULTS-expC.md
    gw = Gateway(cfg)
    done = R.load_done(SUBJ)
    jobs = [(s, m) for s in stims() for m in cfg["models"] if R.trial_id(s, m) not in done]
    print(f"{len(jobs)} trials to run; spent so far {gw.spent():.2f}", flush=True)
    lock, sem = threading.Lock(), {m: threading.Semaphore(cfg["gateway"]["per_model_concurrency"]) for m in cfg["models"]}
    def work(s, m):
        with sem[m]:
            return R.run_trial(gw, cfg, s, m, PHASE)
    n = 0
    with ThreadPoolExecutor(cfg["gateway"]["concurrency"]) as ex:
        for f in as_completed([ex.submit(work, s, m) for s, m in jobs]):
            rec = f.result()
            with lock, SUBJ.open("a") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
            if n % 50 == 0:
                print(f"{n}/{len(jobs)} spent {gw.spent(PHASE):.2f}", flush=True)
    print(f"done; phase spend {gw.spent(PHASE):.2f}")

if __name__ == "__main__":
    main()
