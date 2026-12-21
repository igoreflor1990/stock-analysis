"""Shared loader for Team D: harness frame + D features (point-in-time)."""
import json

import numpy as np
import pandas as pd

from pipeline import harness as hz
from pipeline.settings import CACHE

AGENT = "T-momentum"
F = CACHE / "history" / "tournament" / "D_features.pkl"


def load(period: str) -> pd.DataFrame:
    d = hz.frame(period)
    d = d.reset_index(drop=True)
    d["cik"] = d.cik.astype(int)
    f = pd.read_pickle(F)
    d = d.merge(f, on=["cik", "month"], how="left")
    for c in ["d_dil_1y", "d_dil_3y_pa", "i_d_om", "i_d_gm", "i_d_rev_growth", "i_q_break_raw"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["P"] = d.excess_decline <= -0.25
    # within-month percentile ranks over all eligible names
    for c in ["acc1", "sue_oi", "dom_q", "sue_ni", "sue_rev", "dgm_q", "acc2"]:
        d[f"pr_{c}"] = d.groupby("month")[c].rank(pct=True)
    d["comp3"] = d[["pr_acc1", "pr_sue_oi", "pr_dom_q"]].mean(axis=1, skipna=True)
    d.loc[d[["pr_acc1", "pr_sue_oi", "pr_dom_q"]].notna().sum(axis=1) < 2, "comp3"] = np.nan
    return d


def run(d, rules: dict, period: str, record: bool = True, show=("n_events", "n_names", "per_month", "excess_vs_bench",
                                                                    "median_event_vs_bench", "precision", "lose30_vs_spy",
                                                                    "t_yearly", "years_positive", "top_name_share")):
    rows = []
    for name, mask in rules.items():
        r = hz.assess(d, mask)
        r24 = hz.assess(d, mask, outcome="x_24m")
        if r.get("n_events"):
            r["x24_excess_vs_bench"] = r24.get("excess_vs_bench")
            r["x24_t"] = r24.get("t_yearly")
            r["promotion"] = hz.promotion_check(r)["promote"] if period == "dev" else None
        if record:
            hz.record(AGENT, name, period, r)
        rows.append({"rule": name, **{k: r.get(k) for k in show}, "x24": r.get("x24_excess_vs_bench"),
                     "x24_t": r.get("x24_t"), "promo": r.get("promotion"), "large": r.get("large_share")})
    t = pd.DataFrame(rows).set_index("rule")
    return t


def show(t):
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(t.to_string())
