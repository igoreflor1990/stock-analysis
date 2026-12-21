"""Team D diagnostic: within punished names (dev), mean rel_x_12m by within-month quintile of each feature. Descriptive."""
import pandas as pd
from D_common import load
d = load("dev")
p = d[d.P & d.rel_x_12m.notna()].copy()
out = {}
for c in ["yoy_0", "acc1", "acc2", "n_acc", "dgm_q", "dom_q", "dnm_q", "sue_oi", "sue0_oi", "sue_ni", "sue_rev", "sue_eps",
          "n_oi_up", "fresh_days", "d_dil_1y", "i_d_om", "i_q_break_raw", "excess_decline"]:
    x = p.dropna(subset=[c])
    q = x.groupby("month")[c].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) if len(s) >= 5 else s * float("nan"))
    g = x.assign(q=q).dropna(subset=["q"]).groupby("q").agg(m=("rel_x_12m", "mean"), prec=("rel_x_12m", lambda s: (s > 0).mean()))
    out[c] = list(g.m.round(3)) + list(g.prec.round(2))
print(pd.DataFrame(out, index=[f"Q{i}" for i in range(1, 6)] + [f"p{i}" for i in range(1, 6)]).T.to_string())
