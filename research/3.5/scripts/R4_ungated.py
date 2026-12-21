"""Round 4 (pre-listed before running, main session 2026-12-21): does the index work better WITHOUT the punished gate?
U1 D-054 default index, all eligible names with enough data, excl. top-fifth 3m volatility (within the month's universe)
   and acquisition-distorted, top 15.   U2 = U1 top 30.   U3 Dilution score only, same filters, top 15.
Compared with V11 (gated default) and the equal-weight universe. Full panel incl. delisted, exit penalty 30%.
"""
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import pandas as pd
import R3c_common as c
from pipeline import evaluate as ev

Q = "R4 ungated: D-054 index over all eligible names vs punished-gated"
for period in ["dev", "val"]:
    d = c.with_penalty(c.build(period), "p30")
    d["vol_rank_all"] = d.groupby("month").vol_3m.rank(pct=True)
    base = d.enough_data & ~(d.vol_rank_all > 0.8) & ~d.acq
    runs = {"V11 gated default": (d.gated & ~d.high_vol & ~d.acq, 15, "index"),
            "U1 ungated top15": (base, 15, "index"), "U2 ungated top30": (base, 30, "index"),
            "U3 ungated dilution-only top15": (base, 15, "S_dilution")}
    for oc in ["x_12m", "x_24m"]:
        for name, (sel, n, col) in runs.items():
            r, coh, _ = c.simulate(d, sel, n, col, oc)
            keep = {k: r[k] for k in ["months", "mean", "share_beat_spy", "t_yearly", "uni_mean", "vs_uni", "vs_uni_t",
                                       "share_beat_uni", "knife_share", "turnover"]}
            ev.log_variant(Q, f"{name} [{oc}]", period, keep, agent="R4")
            print(period, oc, name, keep)
