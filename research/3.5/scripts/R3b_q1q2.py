"""R3b (rerun of T2 on the full panel incl. delisted) Q1 (momentum vs reversal) and Q2 (Stabilization inputs): IC, quintile spreads, left tails. Logs every variant."""
import json
import sys

import pandas as pd

import R3b_common as c
from pipeline import evaluate as e

Q1 = ["mom_12_1", "mom_6_1", "ret_1m", "ret_36m", "ret_36_12"]
Q2 = ["days_since_low", "above_low", "days_since_low_3m", "above_low_3m", "ma50_slope_20d", "price_vs_ma200", "ma50_vs_ma200",
      "ma21_vs_ma200", "rsi14", "vol_spike", "vol_3m_vs_1y", "vol_1m_vs_peak6m", "updown_vol_50d", "rel_ind_3m", "vol_3m"]
BIN = ["new_12m_low_10d", "new_1m_low_10d"]
res = {}
for period in ["dev", "val"]:
    p = c.load(period)
    for setname in ["punished", "eligible"]:
        d = p[p[setname]]
        for qn, sigs, outs in [("Q1", Q1, ["x_12m", "x_24m"]), ("Q2", Q2, ["x_12m"])]:
            for s in sigs:
                for o in outs:
                    ic = e.ic(d, s, o)
                    sp = e.spread(d, s, o)
                    r = {"set": setname, "mean_ic": ic.get("mean_ic"), "t_yearly": ic.get("t_yearly"), "months": ic.get("months"),
                         "by_year": ic.get("by_year"), "quintiles": sp.get("quintile_mean"), "q5_minus_q1": sp.get("top_minus_bottom"),
                         "tail_by_q": c.tail_by_q(d, s, o), "n": int(d[[s, o]].dropna().shape[0])}
                    res[(period, setname, qn, s, o)] = r
                    e.log_variant(f"R3b T2rerun-{qn} {'momentum/reversal' if qn == 'Q1' else 'stabilization input'} ({setname})", f"{s} -> {o}", period, r, agent="R3b")
        for s in BIN:
            g = e.group_outcome(d, d[s] == 1)
            res[(period, setname, "Q2", s, "x_12m")] = {"set": setname, **g, "share_flagged": round(float((d[s] == 1).mean()), 3),
                                                        "out_lose_30pct": round(float((d.loc[d[s] != 1, "x_12m"] < -0.3).mean()), 3)}
            e.log_variant(f"R3b T2rerun-Q2 stabilization input ({setname})", f"{s}==1 group -> x_12m", period, res[(period, setname, "Q2", s, "x_12m")], agent="R3b")
pd.to_pickle(res, e.H / "r3b_q1q2.pkl")
rows = []
for k, v in res.items():
    rows.append({"period": k[0], "set": k[1], "q": k[2], "sig": k[3], "out": k[4], **{kk: v.get(kk) for kk in ["mean_ic", "t_yearly", "q5_minus_q1", "n", "diff", "mean_in", "mean_out", "share_in_lose_30pct", "out_lose_30pct", "share_flagged", "n_obs"]},
                 "tailQ1": (v.get("tail_by_q") or [None])[0], "tailQ5": (v.get("tail_by_q") or [None])[-1]})
t = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); pd.set_option("display.max_columns", 30)
t.to_csv(e.H / "r3b_q1q2.csv", index=False)
print(t.drop(columns=["n_obs"]).to_string())
