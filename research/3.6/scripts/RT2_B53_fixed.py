"""RT-audit: B53 with market-cap share-basis errors corrected (and sensitivity checks).

Data errors found (implied share count = mcap / split-adjusted price jumps with no split):
  NTES   pre-2020-10 caps 5.05x too high (ADR ratio changed 25:1 -> 5:1 in 2020; panel.fix_market_caps applies today's
         ratio to all history) -> P/GP own-history discount of -1.2..-1.3 in 2020-10..2022 is an artefact.
  BABA   2020-07+ caps 8.31x too high (8:1 ordinary-share split 2019) -> P/GP looks far ABOVE own history, so BABA's
         2021 punishment can never be flagged.
  WUBA.DL 2016-05+ caps >= 1.60x too high (SEC count switched from ADS-equivalent to ordinary shares; no Yahoo
         anchor for delisted names) -> wrongly in the large bucket.
Correction: rescale the wrong segment by the data's own step so the implied share count is continuous, then recompute
l_pgp, its own-3-year median (earlier months only, as B_build) and the size buckets/benchmarks.
Sensitivity (judgement, not bug fixes): QIHU.DL (ADS = 1.5 ordinary per the company's filings, NEEDS CONFIRMATION;
no step in the data) dropped; spin-off/merger gross-profit lags (HPQ 2015-11..2016-01, FIS 2021) dropped.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from pipeline import evaluate as ev, harness as hz
from pipeline.settings import CACHE
T = CACHE / "history" / "tournament"

FIX = [("NTES", None, "2020-09-30", 1 / 5.05), ("BABA", "2020-07-31", None, 1 / 8.31), ("WUBA.DL", "2016-05-31", None, 1 / 1.60)]


def patched_panel(fix=None):
    fix = FIX if fix is None else fix
    p = pd.read_pickle(ev.H / "panel_full.pkl")
    p = p[p.month <= "2023-12-31"].copy()
    p["scale"] = 1.0
    for s, lo, hi, k in fix:
        m = p.symbol == s
        if lo: m &= p.month >= lo
        if hi: m &= p.month <= hi
        p.loc[m, "scale"] = k
    p["mcap"] = p.mcap * p.scale
    p = p.sort_values(["symbol", "month"])
    p["mcap_peak_12m"] = p.groupby("symbol").mcap.transform(lambda s: s.rolling(12, min_periods=1).max())
    return p.sort_index()


def own_hist(p, col, win=36, minp=24):
    w = p.pivot(index="month", columns="symbol", values=col)
    med = w.shift(1).rolling(win, min_periods=minp).median().stack(future_stack=True)
    return pd.Series(med.reindex(pd.MultiIndex.from_arrays([p.month, p.symbol])).values, index=p.index)


def frame(period, p, bf):
    lo, hi = {"dev": ("2012-01-01", "2021-12-31"), "val": ("2022-01-01", "2023-12-31")}[period]
    d = p[(p.month >= lo) & (p.month <= hi)].copy()
    for h in ["12m", "24m"]:
        d[f"x_{h}"] = d[f"fwd_{h}"] - d[f"fwd_{h}_spy"]
    d = ev.eligible(d)
    d = d.sort_values("dollar_vol_3m", ascending=False)
    d = d[~d.duplicated(["cik", "month"])].sort_index()               # Z/ZG: one row per company-month
    d["delisted"] = d.delisted.fillna(False).astype(bool)
    d["size"] = pd.cut(d.mcap, [0, 2e9, 1e10, np.inf], labels=["small", "mid", "large"], right=False)
    for oc in ["x_12m", "x_24m"]:
        d[f"rel_{oc}"] = d[oc] - d.groupby(["month", "size"], observed=True)[oc].transform("mean")
    return d.join(bf[["l_pgp_fix", "oh3_fix", "oh3_l_pgp"]])


if __name__ == "__main__":
    p = patched_panel()
    bf = pd.read_pickle(T / "B_features.pkl")[["symbol", "month", "l_pgp", "oh3_l_pgp"]]
    bf = bf.merge(p[["symbol", "month", "scale"]], on=["symbol", "month"], how="left")
    bf["l_pgp_fix"] = bf.l_pgp + np.log(bf.scale.fillna(1.0))
    bf["oh3_fix"] = bf.l_pgp_fix - own_hist(bf, "l_pgp_fix")
    bf = p[["symbol", "month"]].reset_index().merge(bf, on=["symbol", "month"], how="left").set_index("index")
    KEY = ["n_events", "n_names", "excess_vs_bench", "median_event_vs_bench", "precision", "t_yearly", "years_positive",
           "top_name", "top_name_share", "lose30_vs_spy"]
    for per in ["dev"]:   # B53 never passed promotion: val must not be read (an earlier run of this script read it by mistake; disclosed in RT2_audit.md)
        d = frame(per, p, bf)
        P, L = d.excess_decline <= -0.25, d["size"] == "large"
        old = hz.frame(per).join(pd.read_pickle(T / "B_features.pkl")[["oh3_l_pgp"]])
        m_old = (old.excess_decline <= -0.25) & (old["size"] == "large") & (old.oh3_l_pgp <= -0.40)
        m_fix = P & L & (d.oh3_fix <= -0.40)
        spin = ((d.symbol == "HPQ") & d.month.between("2015-11-01", "2016-02-29")) | ((d.symbol == "FIS") & d.month.between("2021-01-01", "2021-12-31"))
        runs = {"B53 as reported": (old, m_old), "B53 basis-corrected": (d, m_fix),
                "B53 basis-corrected, no QIHU.DL": (d, m_fix & (d.symbol != "QIHU.DL")),
                "B53 basis-corrected, no QIHU.DL, no spin/merger GP lag": (d, m_fix & (d.symbol != "QIHU.DL") & ~spin)}
        if per == "dev":
            a = set(zip(old[m_old].symbol, old[m_old].month)); b = set(zip(d[m_fix].symbol, d[m_fix].month))
            print("dropped by correction:", pd.Series([s for s, _ in a - b]).value_counts().to_dict())
            print("added by correction:", pd.Series([s for s, _ in b - a]).value_counts().to_dict())
        for k, (dd, m) in runs.items():
            r = hz.assess(dd, m)
            r24 = hz.assess(dd, m, outcome="x_24m")
            print(per, f"{k:55s}", {z: r.get(z) for z in KEY}, "| 24m", r24.get("excess_vs_bench"))
            if k != "B53 as reported":
                hz.record("RT-audit", k, per, r, question="tournament-audit")
            if per == "dev":
                print("    promotion:", {c: v for c, v in hz.promotion_check(r).items()})
