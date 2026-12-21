"""T4 diagnostics: by-year within-month gaps (flagged minus unflagged) for selected flags; no new variants."""
import importlib.util, sys
import pandas as pd
spec = importlib.util.spec_from_file_location("t4", "research/3.5/scripts/T4_flags.py"); t4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(t4)
from pipeline import evaluate as ev
p = t4.features(); P = p[p.excess_decline <= -0.25].reset_index(drop=True)
F = t4.flags(P)
ti, fi = t4.insider_flags(P[P.month >= "2020-07-01"].reset_index(drop=True))
def gaps(t, m, name):
    m = m.fillna(False).astype(bool)
    g = pd.DataFrame({"y": t.month.dt.year, "month": t.month, "f": m, "x": t.x_12m, "tail": t.x_12m < -0.3})
    a = g.groupby(["month", "f"]).agg(x=("x", "mean"), tail=("tail", "mean"), med=("x", "median")).unstack("f").dropna()
    d = pd.DataFrame({k: a[(k, True)] - a[(k, False)] for k in ["x", "tail", "med"]})
    yr = d.groupby(d.index.year).mean().round(3)
    n = g[g.f].groupby("y").size()
    print(f"\n{name}"); print(pd.concat([yr, n.rename("n_flag")], axis=1).T.to_string())
for k in ["10 accruals top decile", "6a short history (too new or since listing)", "3b FCF-SBC<0 & dilution>10%/yr",
          "4a net debt>3xOCF or OCF<=0 & net debt>0", "1d capex heavy & (funded red or capex>rev growth)", "5a receivables gap top decile"]:
    gaps(P, F[k], k)
gaps(ti, fi["8a insider buying >=1 buyer"], "8a insider buying >=1 buyer")
# examples of the accruals flag in val
v = P[F["10 accruals top decile"].fillna(False) & (P.month >= "2022-01-01")]
print(v.groupby("symbol").agg(n=("x_12m", "size"), x12=("x_12m", "mean"), acc=("accruals", "median")).sort_values("n", ascending=False).head(12).round(2).to_string())
# overlap between flags (share of 10 that is also 3a/4a/6a)
for k in ["3a FCF-SBC<0 & dilution>5%/yr", "4a net debt>3xOCF or OCF<=0 & net debt>0", "6a short history (too new or since listing)"]:
    print(k, "overlap with accruals:", round(float((F[k].fillna(False) & F["10 accruals top decile"].fillna(False)).sum() / F["10 accruals top decile"].fillna(False).sum()), 2))
