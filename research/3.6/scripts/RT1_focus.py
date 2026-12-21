"""RT-stats follow-up after RT-audit (dev; val only for rules already read there):
(1) stability slices for A53 and A49 (same set as A42 in RT1_attacks.py);
(2) episode-level incremental value of A42/A53/A49 over BASE (one observation per flag episode: mean over its months
    of event minus same-month, same-size mean of BASE rows not flagged by the rule);
(3) C25 on RT-audit's cleaned Form 4 data (F1) with Z/ZG counted once (dev, and val which the teams already read).
"""
import json

import numpy as np
import pandas as pd

import RT1_common as c
from RT1_attacks import add_cols, ev_stats, slices, fmt, rec
from pipeline import harness as hz

out = {}
d = add_cols(c.load("dev"))
M = c.masks(d)
base_s = d.P & (d.d_dil_1y <= 0.02)
for k in ["A53", "A49"]:
    s = slices(d, M[k], k)
    out[f"slices {k}"] = s
    print(k)
    for nm, v in s.items():
        print(f"   {nm:40s} {fmt(v) if isinstance(v, dict) else v}")
        if isinstance(v, dict) and v.get("n_events"):
            rec(f"RT1 slice {k}: {nm}", "dev", v)

for per in ["dev", "val"]:
    dd = d if per == "dev" else add_cols(c.load("val"))
    MM = M if per == "dev" else c.masks(dd)
    bs = dd.P & (dd.d_dil_1y <= 0.02)
    for k in ["A42", "A53", "A49"]:
        m = MM[k].fillna(False)
        ref = dd[bs & ~m].groupby(["month", "size"], observed=True).rel_x_12m.mean().rename("refm")
        s = dd[m].join(ref, on=["month", "size"]).dropna(subset=["rel_x_12m", "refm"])
        s["diff"] = s.rel_x_12m - s.refm
        s["epi"] = c.episodes(dd, m).loc[s.index]
        e = s.groupby("epi")["diff"].mean()
        e_cost = e - 0.005
        r = {"episodes": int(len(e)), "mean_diff": round(float(e.mean()), 4), "share_pos": round(float((e > 0).mean()), 3),
             "t_naive": round(float(e.mean() / (e.std(ddof=1) / np.sqrt(len(e)))), 2),
             "median_diff": round(float(e.median()), 4), "mean_after_0.5pct_cost": round(float(e_cost.mean()), 4)}
        out[f"episode incremental {k} {per}"] = r
        print("episode-level vs BASE complement", k, per, r)
        rec(f"RT1 episode-level incremental {k} vs BASE complement", per, {"n_events": int(len(s)), **r})

# C25 on cleaned Form 4 data
try:
    import RT2_C24_fixed as f2
    from RT2_common import frame as rt2frame
    for per in ["dev", "val"]:
        x = rt2frame(per).sort_values("dollar_vol_3m", ascending=False)
        x = x[~x.duplicated(["cik", "month"])].sort_index()
        pairs = x[x.P][["cik", "month"]].drop_duplicates()
        f = f2.feats(f2.p, pairs)
        x = x.reset_index().merge(f, on=["cik", "month"], how="left").set_index("index")
        net = (x.nb.fillna(0) >= 1) & (x.usd.fillna(0) > x.usd_s.fillna(0))
        for nm, m in {"C25 cleaned (F1, Z/ZG once)": x.P & (x.mcap >= 1e10) & net,
                      "C24 cleaned (F1, Z/ZG once)": x.P & net}.items():
            r = hz.assess(x, m)
            rec(nm, per, r)
            out[f"{nm} {per}"] = {z: r.get(z) for z in ["n_events", "n_names", "excess_vs_bench", "median_event_vs_bench",
                                                       "precision", "t_yearly", "years_positive", "top_name", "top_name_share"]}
            print(per, nm, out[f"{nm} {per}"])
except Exception as e:  # noqa: BLE001
    print("C25 cleaned rerun failed:", repr(e))
(c.T / "RT1_focus.json").write_text(json.dumps(out, indent=1, default=str))
