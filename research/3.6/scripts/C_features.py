"""Team C: per (cik, month-end) insider + buyback features, point-in-time. Output cache/history/tournament/C_features.pkl"""
import numpy as np
import pandas as pd

from pipeline import harness as hz
from pipeline.settings import CACHE

T = CACHE / "history" / "tournament"
tr = pd.read_pickle(T / "C_trades.pkl")
tr = tr[tr.od]
pairs = pd.concat([hz.frame("dev"), hz.frame("val")])[["cik", "month"]].drop_duplicates()
rows = []
g_tr = dict(tuple(tr.groupby("cik")))
for cik, g in pairs.groupby("cik"):
    t = g_tr.get(cik)
    for m in g.month:
        r = {"cik": cik, "month": m}
        if t is not None:
            k = t[t.filed <= m]
            for W in (91, 182, 365):
                w = k[k.date > m - pd.Timedelta(days=W)]
                b = w[(w.TRANS_CODE == "P") & ~w.routine & (w.value >= 25e3)]
                r[f"nb{W}"] = b.RPTOWNERCIK.nunique()
                r[f"usd{W}"] = b.value.sum()
                r[f"nb_off{W}"] = b[b.officer].RPTOWNERCIK.nunique()
                r[f"ceo{W}"] = b[b.ceo_cfo_strict].value.sum()
                r[f"ceop{W}"] = b[b.ceo_cfo].value.sum()
                inc = (b.shares / (b.after - b.shares)).replace([np.inf, -np.inf], 10).clip(upper=10)
                r[f"maxinc{W}"] = inc.max() if len(b) else 0
                s = w[w.TRANS_CODE == "S"]
                r[f"ns{W}"] = s.RPTOWNERCIK.nunique()
                r[f"usd_s{W}"] = s.value.sum()
                r[f"nb_all{W}"] = w[(w.TRANS_CODE == "P")].RPTOWNERCIK.nunique()
        rows.append(r)
f = pd.DataFrame(rows).fillna(0)
b = pd.read_pickle(T / "C_buyback.pkl")
f = f.merge(b, on=["cik", "month"], how="left")
f.to_pickle(T / "C_features.pkl")
print(f.shape)
print(f[[c for c in f.columns if c.startswith("nb")]].gt(0).mean())
