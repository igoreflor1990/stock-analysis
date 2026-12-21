"""Team C shared helpers: frames with insider/buyback features; run() scores, logs and prints one rule."""
import json

import numpy as np
import pandas as pd

from pipeline import harness as hz
from pipeline.settings import CACHE

T = CACHE / "history" / "tournament"
KEYS = ["n_events", "n_names", "per_month", "excess_vs_bench", "median_event_vs_bench", "precision", "t_yearly",
        "years_positive", "lose30_vs_spy", "bench_lose30", "top_name_share", "top_name", "large_share", "delisted_share"]


def load(period):
    d = hz.frame(period)
    f = pd.read_pickle(T / "C_features.pkl")
    d = d.reset_index().merge(f, on=["cik", "month"], how="left").set_index("index")
    for c in f.columns:
        if c.startswith(("nb", "usd", "ceo", "maxinc", "ns")):
            d[c] = d[c].fillna(0)
    d["pun"] = d.excess_decline <= -0.25
    lag = (d.month - pd.to_datetime(d.bb_end)).dt.days
    d["bby"] = np.where(lag <= 456, d.bb_ttm.fillna(0), 0) / d.mcap
    d["bby_prev"] = np.where(lag <= 456, d.bb_ttm_prev.fillna(0), 0) / d.mcap
    dlag = (d.month - pd.to_datetime(d.div_end)).dt.days
    d["divy"] = np.where(dlag <= 456, d.div_ttm.fillna(0), 0) / d.mcap
    d["div_init"] = (d.divy > 0) & (d.div_ttm_prev.fillna(0) <= 0)
    d["div_up"] = (d.divy > 0) & (d.div_ttm > 1.1 * d.div_ttm_prev.fillna(np.inf))
    d["ins_mcap"] = d.usd182 / d.mcap
    d["large"] = d["size"] == "large"
    d["dil"] = d.d_dil_1y
    return d


def run(d, name, mask, period="dev", log=True, show=True, **kw):
    r = hz.assess(d, mask, **kw)
    if log:
        hz.record("T-insider", name, period, r)
    if show:
        if not r.get("n_events"):
            print(f"{name:60s} no events")
        else:
            pc = hz.promotion_check(r)
            print(f"{name:60s} ev={r['n_events']:5d} nm={r['n_names']:3d} pm={r['per_month']:5.1f} "
                  f"ex={r['excess_vs_bench']:+.3f} med={r['median_event_vs_bench']:+.3f} prec={r['precision']:.3f} "
                  f"t={r['t_yearly']} yp={r['years_positive']} l30={r['lose30_vs_spy']:.3f} top={r['top_name_share']:.2f}"
                  f"({r['top_name']}) lg={r['large_share']:.2f} dl={r['delisted_share']:.2f} PROMOTE={pc['promote']}")
    return r
