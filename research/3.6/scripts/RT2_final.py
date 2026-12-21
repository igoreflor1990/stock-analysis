"""RT-audit: A42 and C24 on the fully corrected frame (share-basis fixes for NTES/BABA/WUBA.DL, Z/ZG counted once,
cleaned Form 4 data for C24). Dev and val (both were already read by the teams). B53: dev only (RT2_B53_fixed.py)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import RT2_B53_fixed as B
from RT2_C24_fixed import p as trades, feats
from pipeline import harness as hz
from pipeline.settings import CACHE
T = CACHE / "history" / "tournament"
KEY = ["n_events", "n_names", "per_month", "excess_vs_bench", "median_event_vs_bench", "precision", "t_yearly",
       "years_positive", "top_name", "top_name_share", "lose30_vs_spy"]
p = B.patched_panel()
bf = p[["symbol", "month"]].assign(l_pgp_fix=np.nan, oh3_fix=np.nan, oh3_l_pgp=np.nan)
a = pd.read_pickle(T / "A_sue.pkl")[["symbol", "month", "eps_yoy"]]
for per in ["dev", "val"]:
    d = B.frame(per, p, bf)
    d = d.reset_index().merge(a, on=["symbol", "month"], how="left").set_index("index")
    P, L = d.excess_decline <= -0.25, d["size"] == "large"
    a42 = P & L & (d.eps_yoy < 0) & (d.d_dil_1y <= 0.02)
    f = feats(trades, d[P][["cik", "month"]].drop_duplicates())
    x = d.reset_index().merge(f, on=["cik", "month"], how="left").set_index("index")
    c24 = P & (x.nb.fillna(0) >= 1) & (x.usd.fillna(0) > x.usd_s.fillna(0))
    for name, dd, m in [("A42 fully corrected", d, a42), ("C24 fully corrected", x, c24)]:
        r = hz.assess(dd, m)
        r24 = hz.assess(dd, m, outcome="x_24m")
        print(per, name, {k: r.get(k) for k in KEY}, "| 24m", r24.get("excess_vs_bench"), r24.get("precision"))
        if per == "dev":
            print("    promotion:", hz.promotion_check(r))
        hz.record("RT-audit", name, per, r, question="tournament-audit")
