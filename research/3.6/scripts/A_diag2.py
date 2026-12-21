"""Diagnostics 2 (dev only): IC within P & >=$2B & low dilution, and within P & >=$2B."""
import pandas as pd
from pipeline import evaluate as ev
from A_common import frame

d = frame("dev")
d["car12"] = d.car1 + d.car2
d["car123"] = d.car1 + d.car2 + d.car3
d["car1_in_fall"] = d.car1.where(d.car1_age < d.high_pos_days)
d["rev_yoy_minus_fall"] = d.rev_yoy.rank(pct=True)
sig = ["share_N", "idE", "idN", "irN", "idNA", "car1", "car1_in_fall", "car12", "car123", "sue_rev", "rev_acc", "rev_yoy",
       "eps_yoy", "sue_eps", "d_dil_1y", "excess_decline", "high_pos_days"]
M2 = d["size"].isin(["mid", "large"])
A = d[d.P & M2 & d.lowdil]
B = d[d.P & M2]
rows = []
for s in sig:
    a = ev.ic(A, s, outcome="rel_x_12m", min_n=8)
    b = ev.ic(B, s, outcome="rel_x_12m")
    rows.append((s, a.get("mean_ic"), a.get("t_yearly"), a.get("share_positive_years"), b.get("mean_ic"), b.get("t_yearly"), b.get("share_positive_years")))
print(pd.DataFrame(rows, columns=["signal", "PM2low_ic", "t", "yrs+", "PM2_ic", "t", "yrs+"]).to_string())
