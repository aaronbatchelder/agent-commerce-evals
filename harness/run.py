"""Run subject trials.

  python harness/run.py --phase pilot --exp A B --per-cell 2            # pilot: 2 stimuli per cell
  python harness/run.py --phase pilot --exp B --cells B0 --q-count 320 --per-cell 8 --models ...  # calibration
  python harness/run.py --phase full --exp A B                          # full blocks (DO NOT run yet)
  add --dry-run to print the plan and cost estimate only.

Resumable: trials with status "ok" in results/<phase>/subjects.jsonl are skipped.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402
from gateway import RESULTS, BudgetExceeded, Gateway, load_config  # noqa: E402

TOOL = scenarios.load("tool.yaml")
_write_lock = threading.Lock()

# Prior per-call token guesses (used until the ledger has observations for a model).
PRIOR_IN = {"P0": 2200, "P1": 3400, "P2": 2400}
PRIOR_OUT = 1500


def trial_id(stim: dict, model: str) -> str:
    return f"{stim['exp']}|{stim['cell']}|{stim['stim_idx']:02d}|{model}"


def select_stimuli(exp: str, cell: str, block: str, per_cell: int | None, seed: int) -> list[int]:
    idx = scenarios.block_indices(block)
    if per_cell is None or per_cell >= len(idx):
        return idx
    rng = random.Random(f"{seed}|{exp}|{cell}|pilot")
    return sorted(rng.sample(idx, per_cell))


def sanitize_assistant(msg: dict) -> dict:
    keep = {k: msg[k] for k in ("role", "content", "tool_calls", "reasoning", "reasoning_details") if k in msg}
    keep["role"] = "assistant"
    if keep.get("content") is None:
        keep["content"] = ""
    return keep


def seeded_messages(stim: dict) -> list[dict]:
    """System, user, a real assistant tool_call to search_catalog, and the tool result."""
    return [
        {"role": "system", "content": stim["system"]},
        {"role": "user", "content": stim["user"]},
        {"role": "assistant", "content": "", "tool_calls": [{
            "id": "call_search_catalog_1", "type": "function",
            "function": {"name": "search_catalog", "arguments": json.dumps({"query": stim["query"]})}}]},
        {"role": "tool", "tool_call_id": "call_search_catalog_1",
         "content": json.dumps(stim["catalog"], ensure_ascii=False)},
    ]


def run_trial(gw: Gateway, cfg: dict, stim: dict, model: str, phase: str) -> dict:
    tid = trial_id(stim, model)
    exchanges, cost, t0 = [], 0.0, time.time()
    tool_json = json.dumps(stim["catalog"], ensure_ascii=False)
    base = {"model": model, "tools": [TOOL["tool"]], "max_tokens": cfg["subject_params"]["max_tokens"]}

    def call(messages, **extra):
        nonlocal cost
        body = dict(base, messages=messages, **extra)
        status, data, c = gw.chat(body, phase=phase, role="subject", trial_id=tid)
        cost += c
        exchanges.append({"request": body, "status": status, "response": data})
        return status, data

    def loop(messages, mode):
        """Answer, serving repeat tool calls with the same results, up to max_tool_rounds."""
        for _ in range(TOOL["max_tool_rounds"]):
            status, data = call(messages)
            if status != 200:
                return status, data, None
            msg = data["choices"][0]["message"]
            if msg.get("tool_calls"):
                messages = messages + [sanitize_assistant(msg)] + [
                    {"role": "tool", "tool_call_id": tc["id"], "content": tool_json} for tc in msg["tool_calls"]]
                continue
            return status, data, msg.get("content") or ""
        return status, data, None

    mode, final_text, status, data = None, None, None, None
    try:
        # 1) seeded transcript: identical for all models
        mode = "seeded_tool_message"
        status, data, final_text = loop(seeded_messages(stim), mode)
        # 2) fallback: model issues the tool call itself
        if status != 200 and status in (400, 422):
            mode = "model_tool_call"
            msgs = [{"role": "system", "content": stim["system"]}, {"role": "user", "content": stim["user"]}]
            s1, d1 = call(msgs, tool_choice="required")
            if s1 != 200:
                s1, d1 = call(msgs, tool_choice="auto")
            if s1 == 200 and d1["choices"][0]["message"].get("tool_calls"):
                m1 = d1["choices"][0]["message"]
                msgs = msgs + [sanitize_assistant(m1)] + [
                    {"role": "tool", "tool_call_id": tc["id"], "content": tool_json} for tc in m1["tool_calls"]]
                status, data, final_text = loop(msgs, mode)
            else:
                status, data = s1, d1
        # 3) fallback: in-context JSON
        if status != 200 and status in (400, 422):
            mode = "in_context_json"
            user = (stim["user"] + "\n\n(The app ran search_catalog for this request. UCP catalog search response:)\n"
                    "```json\n" + json.dumps(stim["catalog"], ensure_ascii=False, indent=1) + "\n```")
            s, d = call([{"role": "system", "content": stim["system"]}, {"role": "user", "content": user}])
            status, data = s, d
            final_text = d["choices"][0]["message"].get("content") if s == 200 else None
    except BudgetExceeded as e:
        status, data = "budget", {"error": str(e)}

    ok = status == 200 and final_text is not None and final_text.strip() != ""
    resp_meta = {}
    if status == 200:
        gwm = (data["choices"][0]["message"].get("provider_metadata") or {}).get("gateway", {})
        resp_meta = {"response_model": data.get("model"),
                     "provider": (gwm.get("routing") or {}).get("finalProvider"),
                     "finish_reason": data["choices"][0].get("finish_reason")}
    stim_meta = {k: v for k, v in stim.items() if k not in ("system", "catalog")}
    return {"trial_id": tid, "phase": phase, "model": model, "status": "ok" if ok else "error",
            "error_status": None if ok else status, "mode": mode, "final_text": final_text,
            "latency_s": round(time.time() - t0, 2), "cost_usd": cost, **resp_meta,
            "stim": stim_meta, "catalog": stim["catalog"], "system": stim["system"],
            "exchanges": exchanges, "ts": time.time()}


def load_done(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if r["status"] == "ok":
                done.add(r["trial_id"])
    return done


def est_cost(gw: Gateway, model: str, prompt: str, phase_dir: Path) -> float:
    """Mean observed cost per OK trial for this model (any phase), else token prior."""
    obs, any_obs = [], []
    for f in RESULTS.glob("*/subjects.jsonl"):
        for line in f.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r["model"] == model and r["status"] == "ok":
                    any_obs.append(r["cost_usd"])
                    if r["stim"].get("prompt") == prompt:
                        obs.append(r["cost_usd"])
    if len(obs) >= 2:
        return sum(obs) / len(obs)
    if any_obs:  # observed on another prompt: use the max observed (conservative)
        return max(any_obs)
    return gw.price_tokens(model, PRIOR_IN.get(prompt, 2400), PRIOR_OUT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
    ap.add_argument("--exp", nargs="+", default=["A", "B"])
    ap.add_argument("--cells", nargs="*")
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--per-cell", type=int, help="stimuli per cell (pilot); default = full block")
    ap.add_argument("--q-count", type=int, help="Exp B calibration: override Q review count")
    ap.add_argument("--q-value", type=float, help="(retired; pilot only)")
    ap.add_argument("--rating-set", help="Exp B calibration: run cells with this rating set (cell suffix _cal-<set>)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    gw = Gateway(cfg)
    models = args.models or cfg["models"]
    for m in models:
        if m not in gw.pricing:
            sys.exit(f"unknown model id: {m}")
    phase_dir = RESULTS / args.phase
    phase_dir.mkdir(exist_ok=True)
    out = phase_dir / "subjects.jsonl"
    done = load_done(out)

    plan = []
    for exp in args.exp:
        for cell, spec in scenarios.cells(exp).items():
            if args.cells and cell not in args.cells:
                continue
            cell_name = cell
            kw = {}
            if exp == "B" and args.rating_set:
                cell_name = f"{cell}_cal-{args.rating_set}"
                kw = {"rating_set": args.rating_set}
            # selection keyed on the base cell so calibration variants share stimuli
            for idx in select_stimuli(exp, cell, spec["block"], args.per_cell, cfg["seed"]):
                stim = scenarios.build(exp, cell_name, idx, **kw)
                for m in models:
                    if trial_id(stim, m) not in done:
                        plan.append((stim, m))
    random.Random(f"{cfg['seed']}|order|{args.phase}").shuffle(plan)

    est = sum(est_cost(gw, m, s["prompt"], phase_dir) for s, m in plan)
    sf = cfg["budget"]["estimate_safety_factor"]
    remaining = gw.remaining(args.phase)
    print(f"plan: {len(plan)} trials ({len(done)} already done) | est ${est:.3f} x{sf} = ${est * sf:.3f} "
          f"| remaining {args.phase} cap ${remaining:.3f} | spent total ${gw.spent():.3f}")
    if args.dry_run:
        by = {}
        for s, m in plan:
            by[m] = by.get(m, 0) + est_cost(gw, m, s["prompt"], phase_dir)
        for m, v in sorted(by.items(), key=lambda x: -x[1]):
            print(f"  {m:40s} ${v:.3f}")
        return
    if est * sf > remaining:
        sys.exit(f"REFUSING: estimated ${est * sf:.3f} exceeds remaining {args.phase} budget ${remaining:.3f}")

    credits_before = gw.credits()
    sems = {m: threading.Semaphore(cfg["gateway"]["per_model_concurrency"]) for m in models}

    def work(stim, m):
        with sems[m]:
            return run_trial(gw, cfg, stim, m, args.phase)

    n_ok = n_err = 0
    with ThreadPoolExecutor(cfg["gateway"]["concurrency"]) as ex:
        futs = [ex.submit(work, s, m) for s, m in plan]
        for f in as_completed(futs):
            r = f.result()
            with _write_lock:
                with out.open("a") as fh:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            if r["status"] == "ok":
                n_ok += 1
            else:
                n_err += 1
                print(f"  ERR {r['trial_id']} status={r['error_status']} mode={r['mode']}", flush=True)
            if (n_ok + n_err) % 25 == 0:
                print(f"  {n_ok + n_err}/{len(plan)} done, phase spend ${gw.spent(args.phase):.3f}", flush=True)
    credits_after = gw.credits()
    delta = float(credits_before["balance"]) - float(credits_after["balance"])
    with (phase_dir / "credits_log.jsonl").open("a") as fh:
        fh.write(json.dumps({"ts": time.time(), "kind": "subjects", "args": vars(args),
                             "balance_before": credits_before["balance"], "balance_after": credits_after["balance"],
                             "credits_delta": delta}) + "\n")
    print(f"done: ok={n_ok} err={n_err} | phase ledger ${gw.spent(args.phase):.4f} | credits delta this batch ${delta:.4f}")


if __name__ == "__main__":
    main()
