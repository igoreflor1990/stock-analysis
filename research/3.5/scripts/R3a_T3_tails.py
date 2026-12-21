"""T3 follow-ups: component ICs on val (printed), quintile MEDIAN outcomes and falling-knife rates by component,
and one post-hoc variant (Intact without billings gap), flagged as post-hoc in the log."""
import numpy as np
import pandas as pd

import R3a_T3_common as T
import R3a_common as RC

for per in ["dev", "val"]:
    p = T.components(T.prepare(per))
    pun = p[p.punished]
    print(f"\n== {per}")
    for c in T.COMP:
        d = pun.dropna(subset=[c, "x_12m"])
        d = d[d.groupby("month")[c].transform("size") >= 15]
        b = d.groupby("month")[c].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
        g = d.groupby(b).x_12m
        med = g.median().round(3).tolist()
        mean = g.mean().round(3).tolist()
        k = d.groupby(b).x_12m.apply(lambda s: (s < -0.3).mean()).round(3).tolist()
        win = d.groupby(b).x_12m.apply(lambda s: (s > 0.5).mean()).round(3).tolist()
        print(f"{c:11} pooled Q1..Q5 mean {mean} median {med} lose>30% {k} win>50% {win}")
    # post-hoc: intact without billings
    rc = ["r_" + c for c in T.INTACT_CHANGE if c != "i_billings_growth_gap"]
    p["intact_no_billings"] = T.mean_avail(p, rc)
    r = T.evaluate_signal(p[p.punished], "intact_no_billings", "T3-Q1 intact parts",
                          "POST-HOC intact_change without billings gap [punished]", per)
    print("post-hoc intact without billings:", T.fmt(r))
    # post-hoc: 4 core change parts only (rev growth, gm, om, fcf-sbc margin)
    core = ["r_i_d_rev_growth", "r_i_d_gm", "r_i_d_om", "r_i_d_fcf_sbc_m"]
    p["intact_core4"] = T.mean_avail(p, core)
    r = T.evaluate_signal(p[p.punished], "intact_core4", "T3-Q1 intact parts",
                          "POST-HOC intact core 4 change parts [punished]", per)
    print("post-hoc intact core4:", T.fmt(r))
