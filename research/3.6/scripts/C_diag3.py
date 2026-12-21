"""Team C diagnostic (C24 only, no new rule): outcome by months since the episode's first flag; episode-level view."""
import sys
sys.path.insert(0, "research/3.6/scripts")
import pandas as pd
from C_common import load
d = load("dev")
m = d.pun & (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
s = d[m].sort_values(["symbol", "month"]).copy()
s["gap"] = s.groupby("symbol").month.diff().dt.days.fillna(9999)
s["ep"] = (s.gap > 366).cumsum()
s["k"] = s.groupby("ep").cumcount()
s["kb"] = pd.cut(s.k, [-1, 0, 2, 5, 100], labels=["1st", "2-3", "4-6", "7+"])
print(s.groupby("kb", observed=True).rel_x_12m.agg(["count", "mean", "median", lambda x: (x > 0).mean()]))
e = s.groupby("ep").agg(sym=("symbol", "first"), start=("month", "first"), n=("k", "size"), rel=("rel_x_12m", "mean"))
print("episodes", len(e), "mean of episode means", round(e.rel.mean(), 3), "median", round(e.rel.median(), 3), "share>0", round((e.rel > 0).mean(), 3))
print(e.sort_values("n", ascending=False).head(12).to_string())
