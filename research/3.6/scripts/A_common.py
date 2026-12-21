"""Shared helpers for T-news (team A). Every rule scored with harness.assess and logged with harness.record."""
import json
import numpy as np
import pandas as pd
from pipeline import harness as hz
from pipeline.settings import CACHE

OUT = CACHE / "history" / "tournament"
AGENT = "T-news"
_cache = {}


def frame(period):
    if period not in _cache:
        d = hz.frame(period)
        f = pd.read_pickle(OUT / "A_features.pkl")
        d = d.merge(f, on=["symbol", "month"], how="left", suffixes=("", "_f"))
        d.index = pd.RangeIndex(len(d))
        d["P"] = d.excess_decline <= -0.25
        d["large"] = d["size"] == "large"
        d["share_N"] = np.where(d.fall < -0.05, d.fallN / d.fall, np.nan)      # share of raw fall on non-earnings days
        d["share_idN"] = np.where(d.fall - d.mkt < -0.05, d.idN / (d.fall - d.mkt), np.nan)
        d["lowdil"] = d.d_dil_1y <= 0.02
        sfx = pd.read_pickle(OUT / "A_sue.pkl") if (OUT / "A_sue.pkl").exists() else None
        if sfx is not None:
            d = d.merge(sfx, on=["symbol", "month"], how="left")
            d.index = pd.RangeIndex(len(d))
        _cache[period] = d
    return _cache[period]


KEYS = ["n_events", "n_names", "per_month", "excess_vs_bench", "median_event_vs_bench", "precision", "lose30_vs_spy",
        "bench_lose30", "t_yearly", "years_positive", "top_name_share", "top_name", "large_share"]


def run(rule, mask_fn, period="dev", rank=None, n=None, log=True, outcome="x_12m"):
    d = frame(period)
    m = mask_fn(d)
    r = hz.assess(d, m, rank=rank, n=n, outcome=outcome)
    if log:
        hz.record(AGENT, rule, period, r)
    pc = hz.promotion_check(r) if period == "dev" else None
    short = {k: r.get(k) for k in KEYS}
    print(f"[{period}] {rule}\n    {json.dumps(short)}" + (f"\n    promote={pc['promote']}" if pc else ""))
    if r.get("n_events"):
        print("    by_year", r["by_year"])
    return r, pc
