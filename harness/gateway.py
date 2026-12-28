"""Vercel AI Gateway client: pricing, credits, retries, and a cost ledger.

The API key is read from a file and only ever placed in the Authorization
header. It is never printed, logged, or written to results.
"""
from __future__ import annotations

import json
import os
import random
import threading
import time
from pathlib import Path

import httpx
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
LEDGER = RESULTS / "ledger.jsonl"
PRICING_CACHE = RESULTS / "models_pricing.json"


def load_config() -> dict:
    return yaml.safe_load((HERE / "config.yaml").read_text())


class BudgetExceeded(RuntimeError):
    pass


class Gateway:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        g = cfg["gateway"]
        self.base = g["base_url"].rstrip("/")
        self._key = Path(os.path.expanduser(g["key_file"])).read_text().strip()
        self.timeout = g["timeout_s"]
        self.max_retries = g["max_retries"]
        self.client = httpx.Client(timeout=self.timeout,
                                   limits=httpx.Limits(max_connections=64))
        self._lock = threading.Lock()
        self.pricing = self._load_pricing()
        self._spent_total = 0.0
        self._spent_phase: dict[str, float] = {}
        for r in self.ledger_rows():
            self._add_spend(r["phase"], r["cost_usd"])

    # ---------- auth / misc ----------
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}

    def credits(self) -> dict:
        r = self.client.get(f"{self.base}/credits", headers=self._headers())
        r.raise_for_status()
        return r.json()

    def _load_pricing(self) -> dict:
        r = self.client.get(f"{self.base}/models", headers=self._headers())
        r.raise_for_status()
        data = r.json()["data"]
        pricing = {m["id"]: {"pricing": m.get("pricing") or {},
                             "tags": m.get("tags") or [],
                             "released": m.get("released"),
                             "name": m.get("name")} for m in data}
        PRICING_CACHE.write_text(json.dumps(
            {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "models": {k: v for k, v in pricing.items()
                        if k in set(self.cfg["models"]) | set(self.cfg["judges"])}},
            indent=1))
        return pricing

    def supports_tools(self, model: str) -> bool:
        return "tool-use" in self.pricing.get(model, {}).get("tags", [])

    # ---------- cost ----------
    def compute_cost(self, model: str, usage: dict) -> float:
        p = self.pricing.get(model, {}).get("pricing", {})
        pin = float(p.get("input", 0) or 0)
        pout = float(p.get("output", 0) or 0)
        pcache = float(p.get("input_cache_read", pin) or pin)
        pt = usage.get("prompt_tokens", 0) or 0
        ct = usage.get("completion_tokens", 0) or 0
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
        return (pt - cached) * pin + cached * pcache + ct * pout

    def price_tokens(self, model: str, prompt_tokens: float, completion_tokens: float) -> float:
        p = self.pricing.get(model, {}).get("pricing", {})
        return prompt_tokens * float(p.get("input", 0) or 0) + completion_tokens * float(p.get("output", 0) or 0)

    # ---------- ledger ----------
    def ledger_rows(self) -> list[dict]:
        if not LEDGER.exists():
            return []
        return [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]

    def _add_spend(self, phase: str, cost: float):
        self._spent_total += cost
        self._spent_phase[phase] = self._spent_phase.get(phase, 0.0) + cost

    def spent(self, phase: str | None = None) -> float:
        with self._lock:
            return self._spent_total if phase is None else self._spent_phase.get(phase, 0.0)

    def remaining(self, phase: str) -> float:
        b = self.cfg["budget"]
        global_left = b["global_cap_usd"] - self.spent()
        phase_left = b["phase_caps_usd"].get(phase, b["global_cap_usd"]) - self.spent(phase)
        return min(global_left, phase_left)

    def _record(self, phase: str, role: str, model: str, trial_id: str, usage: dict, status: int):
        computed = self.compute_cost(model, usage) if usage else 0.0
        reported = usage.get("cost") if usage else None
        cost = max(computed, float(reported or 0))
        row = {"ts": time.time(), "phase": phase, "role": role, "model": model,
               "trial_id": trial_id, "status": status,
               "prompt_tokens": usage.get("prompt_tokens") if usage else None,
               "completion_tokens": usage.get("completion_tokens") if usage else None,
               "reasoning_tokens": ((usage or {}).get("completion_tokens_details") or {}).get("reasoning_tokens"),
               "cached_tokens": ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens"),
               "cost_computed": computed, "cost_reported": reported, "cost_usd": cost}
        with self._lock:
            with LEDGER.open("a") as f:
                f.write(json.dumps(row) + "\n")
            self._add_spend(phase, cost)
        return cost

    # ---------- chat ----------
    def chat(self, body: dict, *, phase: str, role: str, trial_id: str) -> tuple[int, dict, float]:
        """POST chat/completions with retry/backoff. Returns (status, json, cost)."""
        if self.remaining(phase) <= 0:  # hard stop, checked before every call
            raise BudgetExceeded(f"{phase} budget exhausted")
        last_exc = None
        for attempt in range(self.max_retries + 1):
            try:
                r = self.client.post(f"{self.base}/chat/completions", json=body, headers=self._headers())
                try:
                    data = r.json()
                except Exception:
                    data = {"_raw_text": r.text[:4000]}
                usage = data.get("usage") or {}
                cost = self._record(phase, role, body["model"], trial_id, usage, r.status_code) if usage else 0.0
                if r.status_code == 200:
                    return 200, data, cost
                if r.status_code in (408, 409, 425, 429, 500, 502, 503, 504, 529) and attempt < self.max_retries:
                    ra = r.headers.get("retry-after")
                    delay = float(ra) if ra and ra.replace(".", "").isdigit() else min(60, 2 ** attempt * 2)
                    time.sleep(delay + random.random())
                    continue
                return r.status_code, data, cost
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last_exc = e
                if attempt < self.max_retries:
                    time.sleep(min(60, 2 ** attempt * 2) + random.random())
                    continue
        return -1, {"error": f"transport: {type(last_exc).__name__}: {last_exc}"}, 0.0
