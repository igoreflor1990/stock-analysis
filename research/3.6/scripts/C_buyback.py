"""Team C: point-in-time buyback and dividend features from SEC company facts (as filed by each month-end).
Output: cache/history/tournament/C_buyback.pkl keyed by (cik, month), dev+val months only (<= 2023-12)."""
import gzip
import json
from datetime import date

import pandas as pd

from pipeline import harness as hz
from pipeline import sec
from pipeline.settings import CACHE

TAGS = {"bb": ["PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"],
        "div": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends", "PaymentsOfOrdinaryDividends"]}


def raw(facts, tags):
    out = []
    for i, t in enumerate(tags):
        for ns in ("us-gaap", "ifrs-full"):
            node = facts.get("facts", {}).get(ns, {}).get(t)
            if not node:
                continue
            for unit, vals in node["units"].items():
                if unit != "USD":
                    continue
                for v in vals:
                    if v.get("start"):
                        out.append({"start": v["start"], "end": v["end"], "val": v["val"], "filed": v.get("filed") or "9999",
                                    "prio": i})
    return out


def asof_ttm(items, day):
    """TTM ending at the latest period end filed by `day` (first-priority tag per period, latest filing wins)."""
    best = {}
    for v in items:
        if v["filed"] > day:
            continue
        k = (v["start"], v["end"])
        b = best.get(k)
        if b is None or (v["prio"], b["filed"]) < (b["prio"], v["filed"]):
            best[k] = v
    if not best:
        return None, None
    sr = sorted(best.values(), key=lambda v: (v["end"], v["start"]))
    end = max(v["end"] for v in sr)
    r = sec.ttm(sr, end)
    if r is None:  # fall back to the latest end that gives a TTM
        for e in sorted({v["end"] for v in sr}, reverse=True)[1:4]:
            r = sec.ttm(sr, e)
            if r:
                break
    return (r["val"], r["end"]) if r else (None, None)


d = pd.concat([hz.frame("dev"), hz.frame("val")])
pairs = d[["cik", "month"]].drop_duplicates()
rows = []
for cik, g in pairs.groupby("cik"):
    f = CACHE / "sec" / f"facts_{cik}.gz"
    facts = json.loads(gzip.decompress(f.read_bytes())) if f.exists() else {}
    it = {k: raw(facts, v) for k, v in TAGS.items()}
    for m in g.month:
        day = m.strftime("%Y-%m-%d")
        prev = (m - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
        r = {"cik": cik, "month": m}
        for k in TAGS:
            r[f"{k}_ttm"], r[f"{k}_end"] = asof_ttm(it[k], day)
            r[f"{k}_ttm_prev"], _ = asof_ttm(it[k], prev)
            r[f"{k}_tagged"] = bool(it[k])
        rows.append(r)
out = pd.DataFrame(rows)
out.to_pickle(CACHE / "history" / "tournament" / "C_buyback.pkl")
print(out.shape, out.bb_ttm.notna().mean(), out.div_ttm.notna().mean(), out.bb_tagged.mean())
print(out.describe().T.to_string())
