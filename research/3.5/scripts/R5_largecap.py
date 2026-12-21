"""Round 5 (pre-listed before running, main session 2026-12-21, user question 'focus on larger caps only?').
Size floors applied to that month's market cap: L10 >= $10B, L25 >= $25B, L50 >= $50B.
Within each: (a) punished vs rest and depth IC; (b) D-054 default (gated, excl. high vol and acquisition-distorted;
high vol = top fifth of 3m vol among that size group's punished names), top 10; (c) ungated top 10 with the same filters;
benchmarks: equal-weight same-size universe, and all-size eligible universe. Index ranks as in the live screen
(percentiles across the month's full eligible universe). Full panel incl. delisted; exit penalty 30%.
"""
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import numpy as np
import pandas as pd
import R3c_common as c
from pipeline import evaluate as ev

Q = "R5 large caps only: punished effect and D-054 index within size floors"
out = {}
for period in ["dev", "val"]:
    full = c.with_penalty(c.build(period), "p30")
    mc = ev.eligible(ev.load(period))[["symbol", "month", "mcap"]]
    full = full.merge(mc, on=["symbol", "month"], how="left") if "mcap" not in full else full
    for name, floor in [("L10", 1e10), ("L25", 2.5e10), ("L50", 5e10)]:
        d = full[full.mcap >= floor].copy()
        d["vol_rank_pun"] = d[d.punished].groupby("month").vol_3m.rank(pct=True)
        d["high_vol"] = d.vol_rank_pun > 0.8
        d["vol_rank_all"] = d.groupby("month").vol_3m.rank(pct=True)
        for oc in ["x_12m", "x_24m"]:
            dd = d.dropna(subset=[oc])
            pun, rest = dd[dd.punished].groupby("month")[oc].mean(), dd[~dd.punished].groupby("month")[oc].mean()
            gap = (pun - rest).dropna()
            dd = dd.assign(depth=-dd.excess_decline)
            ic = ev.ic(dd[dd.punished], "depth", oc) if dd.punished.sum() > 50 else {}
            sizes = {"names_per_month": round(float(d.groupby("month").size().mean()), 1),
                     "punished_per_month": round(float(d[d.punished].groupby("month").size().mean()), 1),
                     "punished_minus_rest": round(float(gap.mean()), 4), "gap_t": c._yt(gap),
                     "depth_ic_in_punished": ic.get("mean_ic"), "depth_ic_t": ic.get("t_yearly"),
                     "lose30_punished": round(float((dd[dd.punished][oc] < -0.3).mean()), 3),
                     "lose30_rest": round(float((dd[~dd.punished][oc] < -0.3).mean()), 3)}
            res = {"size_group": sizes}
            for vname, sel in {"default gated top10": d.gated & ~d.high_vol & ~d.acq,
                               "ungated top10": d.enough_data & ~(d.vol_rank_all > 0.8) & ~d.acq}.items():
                r, coh, _ = c.simulate(d, sel, 10, "index", oc)   # vs_uni here = vs same-size universe
                allu = full.groupby("month")[oc].mean().reindex(coh.index)
                res[vname] = {k: r[k] for k in ["months", "avg_names", "mean", "share_beat_spy", "t_yearly", "uni_mean",
                                                 "vs_uni", "vs_uni_t", "share_beat_uni", "knife_share"]}
                res[vname]["vs_all_size_universe"] = round(float((coh - allu).mean()), 4)
                res[vname]["vs_all_t"] = c._yt((coh - allu).dropna())
            ev.log_variant(Q, f"{name} [{oc}]", period, res, agent="R5")
            out[(period, name, oc)] = res
            print(period, name, oc, res, flush=True)
