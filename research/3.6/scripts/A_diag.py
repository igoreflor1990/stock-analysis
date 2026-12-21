"""Diagnostics (disclosed in the report, not rules): monthly rank IC of each candidate signal with rel_x_12m,
within punished names (all sizes, and large+mid >= $2B since large alone has ~13 names/month -> min_n 8)."""
import pandas as pd
from pipeline import evaluate as ev
from A_common import frame

d = frame("dev")
d["car12"] = d.car1 + d.car2
d["car123"] = d.car1 + d.car2 + d.car3
d["sue_x_fall"] = d.sue_rev.rank(pct=True) - d.excess_decline.rank(pct=True)
sig = ["share_N", "idE", "idN", "irE", "irN", "idA", "idNA", "car1", "car1_ind", "car12", "car123", "n_events_in_fall",
       "sue_rev", "sue_eps", "rev_acc", "rev_yoy", "eps_yoy", "eps_acc"]
P = d[d.P]
rows = []
for s in sig:
    a = ev.ic(P, s, outcome="rel_x_12m")
    b = ev.ic(P[P.large], s, outcome="rel_x_12m", min_n=6)
    c = ev.ic(d[d.large], s, outcome="rel_x_12m")
    rows.append((s, a.get("mean_ic"), a.get("t_yearly"), b.get("mean_ic"), b.get("t_yearly"), c.get("mean_ic"), c.get("t_yearly")))
print(pd.DataFrame(rows, columns=["signal", "P_ic", "P_t", "Plarge_ic", "Plarge_t", "allLarge_ic", "allLarge_t"]).to_string())
