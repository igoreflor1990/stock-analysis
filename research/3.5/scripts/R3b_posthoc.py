"""R3b (rerun of T2 on the full panel incl. delisted) post-hoc checks (NOT pre-listed; reported as such): is above_low_3m just volatility? Quintile detail for vol_3m and above_low_3m."""
import numpy as np
import pandas as pd

import R3b_common as c
from pipeline import evaluate as e

for period in ["dev", "val"]:
    p = c.load(period)
    d = p[p.punished].copy()
    # residualize above_low_3m on vol_3m (monthly rank regression)
    res = []
    for m, g in d.dropna(subset=["above_low_3m", "vol_3m"]).groupby("month"):
        a, v = g.above_low_3m.rank(pct=True), g.vol_3m.rank(pct=True)
        b = np.polyfit(v, a, 1)
        res.append(pd.Series(a - np.polyval(b, v), index=g.index))
    d["above_low_3m_resid_vol"] = pd.concat(res)
    for s in ["above_low_3m", "above_low_3m_resid_vol", "vol_3m"]:
        ic = e.ic(d, s); sp = e.spread(d, s)
        med = []
        x = d.dropna(subset=[s, "x_12m"])
        b = x.groupby("month")[s].transform(lambda z: pd.qcut(z.rank(method="first"), 5, labels=False) if len(z) >= 15 else np.nan)
        med = x.groupby(b).x_12m.median().round(3).tolist()
        r = {"mean_ic": ic.get("mean_ic"), "t_yearly": ic.get("t_yearly"), "by_year": ic.get("by_year"), "quintile_mean": sp.get("quintile_mean"),
             "quintile_median_pooled": med, "tail_by_q": c.tail_by_q(d, s)}
        e.log_variant("R3b T2rerun-posthoc (not pre-listed) punished", f"{s} -> x_12m", period, r, agent="R3b")
        print(period, s, r)
    print(period, "corr above_low_3m vs vol_3m (spearman):", round(d[["above_low_3m", "vol_3m"]].corr("spearman").iloc[0, 1], 2),
          "vs ret_1m:", round(d[["above_low_3m", "ret_1m"]].corr("spearman").iloc[0, 1], 2))
