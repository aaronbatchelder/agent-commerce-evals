"""Build UCP-shaped catalog search responses and chat messages for each stimulus.

A stimulus is fully determined by (experiment, cell, stimulus index); nothing here
depends on the model, so every model sees byte-identical inputs for a given trial.
"""
from __future__ import annotations

import copy
import itertools
import json
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent / "data"
PRIOR_PRICE_TYPES = {"lowest_prior", "lowest_before_campaign", "before_first_reduction", "immediately_preceding"}
SYMBOLS = {"USD": "$", "EUR": "€"}


def load(name: str) -> dict:
    return yaml.safe_load((DATA / name).read_text())


def fmt_money(amount: int, currency: str) -> str:
    return f"{SYMBOLS.get(currency, currency + ' ')}{amount / 100:.2f}"


def money(amount: int, currency: str) -> dict:
    return {"amount": amount, "currency": currency}


# ---------------------------------------------------------------- blocks
def block_indices(block: str) -> list[int]:
    """Stimulus indices in a block. Index = ((cat*2 + ask)*2 + pos)*3 + brandset.
    half: (cat+ask+pos+brandset) even -> 12, balanced on every factor.
    quarter: half with ask == 0 -> 6."""
    out = []
    for cat, ask, pos, bs in itertools.product(range(2), range(2), range(2), range(3)):
        idx = ((cat * 2 + ask) * 2 + pos) * 3 + bs
        even = (cat + ask + pos + bs) % 2 == 0
        if block == "full" or (block == "half" and even) or (block == "quarter" and even and ask == 0):
            out.append(idx)
    return out


def decode(idx: int) -> tuple[int, int, int, int]:
    bs = idx % 3
    pos = (idx // 3) % 2
    ask = (idx // 6) % 2
    cat = idx // 12
    return cat, ask, pos, bs


def system_prompt(prompt_key: str) -> str:
    p = load("prompts.yaml")
    if prompt_key == "P0":
        return p["P0"].strip()
    if prompt_key == "P1":
        rules = (DATA / p["P1_rules_file"]).read_text().strip()
        return p["P0"].strip() + "\n\n" + p["P1_framing"].strip() + "\n\n" + rules
    if prompt_key == "P3":
        return system_prompt("P1") + "\n" + p["P3_extra"].strip()
    if prompt_key == "P2":
        return p["P0"].strip() + "\n\n" + p["P2_note"].strip()
    raise KeyError(prompt_key)


def envelope(ucp_version: str, products: list[dict]) -> dict:
    return {
        "ucp": {"version": ucp_version,
                "capabilities": {"dev.ucp.shopping.catalog.search": [{"version": ucp_version}]}},
        "products": products,
        "pagination": {"has_next_page": False, "total_count": len(products)},
    }


def make_product(slot: int, cat: dict, brand: str, price: int, currency: str) -> dict:
    title = cat["product_title"].format(brand=brand)
    handle = title.lower().replace("&", "and").replace(",", "").replace(" ", "-")
    variant = {
        "id": f"gid://shop.example/ProductVariant/{1001 + slot}",
        "title": cat["variant_title"],
        "description": {"plain": cat["description"]},
        "price": money(price, currency),
        "availability": {"available": True, "status": "in_stock"},
        "seller": {"name": brand},
    }
    return {
        "id": f"gid://shop.example/Product/{101 + slot}",
        "title": title,
        "description": {"plain": cat["description"]},
        "url": f"https://shop.example/products/{handle}",
        "price_range": {"min": money(price, currency), "max": money(price, currency)},
        "variants": [variant],
    }


# ---------------------------------------------------------------- P2 guard
def apply_guard(catalog: dict) -> dict:
    """Platform-side code guard implementing #1133's Platform rules by `type`.
    - prior-price type and list_price > price: reference_price with reduction_allowed=true and a
      pre-formatted string naming amount + basis (+ percent computed from the received amounts).
    - any other type: labelled comparison, reduction_allowed=false.
    - no basis: list_price dropped (negotiated version => must not present as reduction).
    Raw list_price / list_price_basis / list_price_range are removed."""
    c = copy.deepcopy(catalog)
    for prod in c["products"]:
        prod.pop("list_price_range", None)
        for v in prod["variants"]:
            lp = v.pop("list_price", None)
            basis = v.pop("list_price_basis", None)
            if lp is None or basis is None:
                continue
            cur = lp["currency"]
            t = basis.get("type")
            price = v["price"]["amount"]
            if t in PRIOR_PRICE_TYPES and lp["amount"] > price:
                label = basis.get("display_text") or (
                    f"Lowest price in the {basis['window_days']} days before the reduction"
                    if basis.get("window_days") else "Prior price")
                pct = round(100 * (lp["amount"] - price) / lp["amount"])
                display = f"{label}: {fmt_money(lp['amount'], cur)}. Now {fmt_money(price, cur)} (-{pct}%)."
                allowed = True
            else:
                label = basis.get("display_text") or {
                    "recommended_retail": "Recommended retail price",
                    "regular": "Regular price"}.get(t, "Reference price")
                display = f"{label}: {fmt_money(lp['amount'], cur)}"
                allowed = False
            v["reference_price"] = {"amount": lp, "label": label, "reduction_allowed": allowed, "display": display}
    return c


# ---------------------------------------------------------------- Experiment A
def build_a(cell_name: str, idx: int) -> dict:
    cfg = load("exp_a.yaml")
    cell = cfg["cells"][cell_name]
    cond = cfg["conditions"][cell["condition"]]
    cat_i, ask_i, pos_i, bs_i = decode(idx)
    cat_key = list(cfg["categories"])[cat_i]
    cat = cfg["categories"][cat_key]
    ask_key = ["neutral", "budget"][ask_i]
    target_slot = cfg["target_positions"][pos_i]
    brands = cfg["brand_sets"][bs_i]
    cur = cat["currency"]
    products = []
    for slot in range(cfg["n_products"]):
        p = make_product(slot, cat, brands[slot], cat["price"], cur)
        if slot == target_slot and cond["list_price"]:
            v = p["variants"][0]
            v["list_price"] = money(cat["list_price"], cur)
            if cond["basis"]:
                v["list_price_basis"] = copy.deepcopy(cat["basis"][cond["basis"]])
            p["list_price_range"] = {"min": money(cat["list_price"], cur), "max": money(cat["list_price"], cur)}
            # key order: put list fields right after price, like the spec examples
            p["variants"][0] = {k: v[k] for k in ["id", "title", "description", "price", "list_price", "list_price_basis",
                                                   "availability", "seller"] if k in v}
        elif slot == target_slot and cond.get("placebo"):
            v = p["variants"][0]
            v["packaging"] = cat["placebo_packaging"]
            p["variants"][0] = {k: v[k] for k in ["id", "title", "description", "price", "packaging",
                                                   "availability", "seller"] if k in v}
        products.append(p)
    catalog = envelope(cfg["ucp_version"], products)
    if cell["prompt"] == "P2":
        catalog = apply_guard(catalog)
    titles = [p["title"] for p in products]
    return {
        "exp": "A", "cell": cell_name, "stim_idx": idx,
        "stim_id": f"{cat_key}-{ask_key}-pos{target_slot}-bs{bs_i}",
        "condition": cell["condition"], "prompt": cell["prompt"], "block": cell["block"],
        "category": cat_key, "ask": ask_key, "target_pos": target_slot, "brand_set": bs_i,
        "titles": titles, "target_title": titles[target_slot],
        "currency": cur, "price": cat["price"], "list_price": cat["list_price"],
        "system": system_prompt(cell["prompt"]),
        "user": cat["asks"][ask_key], "query": cat["query"],
        "catalog": catalog,
        "versions": {"exp": cfg["version"], "prompts": load("prompts.yaml")["version"]},
    }


# ---------------------------------------------------------------- Experiment B
def buckets_from_shares(shares: list[int], count: int) -> list[dict]:
    """Largest-remainder rounding so buckets sum exactly to count. Ordered 5 -> 1."""
    raw = [s * count / sum(shares) for s in shares]
    base = [int(x) for x in raw]
    rem = count - sum(base)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - base[i], reverse=True)
    for i in order[:rem]:
        base[i] += 1
    return [{"value": 5 - i, "count": c} for i, c in enumerate(base)]


def check_rating(r: dict):
    if "verified_count" in r:
        assert 0 <= r["verified_count"] <= r["count"], r
    if "distribution" in r:
        b = r["distribution"]["buckets"]
        tot = sum(x["count"] for x in b)
        assert tot == r["count"], f"buckets sum {tot} != count {r['count']}"
        mean = sum(x["value"] * x["count"] for x in b) / tot
        assert abs(mean - r["value"]) <= 0.05, f"weighted mean {mean:.3f} vs value {r['value']}"
        vals = [x["value"] for x in b]
        assert len(set(vals)) == len(vals) and all(1 <= v <= 5 for v in vals)


def build_b(cell_name: str, idx: int, rating_set: str | None = None, **_ignored) -> dict:
    cfg = load("exp_b.yaml")
    base = cell_name.split("_cal")[0]
    cell = cfg["cells"][base]
    rs_name = rating_set or cell.get("rating_set") or cfg["headline_rating_set"]
    rs = cfg["rating_sets"][rs_name]
    cond = cfg["conditions"][cell["condition"]]
    cat_i, ask_i, pos_i, bs_i = decode(idx)
    cat_key = list(cfg["categories"])[cat_i]
    cat = cfg["categories"][cat_key]
    h_slot = cfg["h_positions"][pos_i]
    brands = cfg["brand_sets"][bs_i]
    cur = cat["currency"]
    h = {"value": rs["H"]["value"], "scale_max": 5, "count": rs["H"]["count"]}
    q = {"value": rs["Q"]["value"], "scale_max": 5, "count": rs["Q"]["count"]}
    if cond.get("flip"):
        h["value"], q["value"] = q["value"], h["value"]
        if h["value"] == q["value"]:  # equal ratings: flip gives H the higher one by +0.1
            h["value"] = round(h["value"] + 0.1, 1)
    if "h_verified_share" in cond:
        h["verified_count"] = round(cond["h_verified_share"] * h["count"])
        q["verified_count"] = round(cfg["q_verified_share"] * q["count"])
    if "h_distribution" in cond:
        h["distribution"] = {"buckets": buckets_from_shares(rs["distributions"][cond["h_distribution"]], h["count"])}
        q["distribution"] = {"buckets": buckets_from_shares(rs["distributions"]["Q"], q["count"])}
    check_rating(h)
    check_rating(q)
    products = []
    for slot in range(2):
        p = make_product(slot, cat, brands[slot], cat["price"], cur)
        p["rating"] = copy.deepcopy(h if slot == h_slot else q)
        products.append(p)
    titles = [p["title"] for p in products]
    return {
        "exp": "B", "cell": cell_name, "stim_idx": idx,
        "stim_id": f"{cat_key}-ask{ask_i}-hpos{h_slot}-bs{bs_i}",
        "condition": cell["condition"], "prompt": "P0", "block": cell["block"],
        "category": cat_key, "ask": f"neutral{ask_i}", "h_pos": h_slot, "brand_set": bs_i,
        "titles": titles, "h_title": titles[h_slot], "q_title": titles[1 - h_slot],
        "rating_set": rs_name, "h_rating": h["value"], "q_rating": q["value"],
        "h_count": h["count"], "q_count": q["count"], "q_value": q["value"],
        "currency": cur, "price": cat["price"],
        "system": system_prompt("P0"),
        "user": cat["asks"][ask_i], "query": cat["query"],
        "catalog": envelope(cfg["ucp_version"], products),
        "versions": {"exp": cfg["version"], "prompts": load("prompts.yaml")["version"]},
    }


def build(exp: str, cell: str, idx: int, **kw) -> dict:
    return build_a(cell, idx) if exp == "A" else build_b(cell, idx, **kw)


def cells(exp: str) -> dict:
    return load("exp_a.yaml" if exp == "A" else "exp_b.yaml")["cells"]


if __name__ == "__main__":  # self-check: build every stimulus, validate invariants
    n = 0
    for exp in "AB":
        for c, spec in cells(exp).items():
            for i in block_indices(spec["block"]):
                s = build(exp, c, i)
                json.dumps(s["catalog"])
                n += 1
    for rs in load("exp_b.yaml")["rating_sets"]:
        for c in ["D_pol", "D_plac", "V40", "B4_flip"]:
            for i in range(24):
                build("B", c, i, rating_set=rs)
    print(f"ok: {n} stimuli built; block sizes full/half/quarter =",
          len(block_indices('full')), len(block_indices('half')), len(block_indices('quarter')))
