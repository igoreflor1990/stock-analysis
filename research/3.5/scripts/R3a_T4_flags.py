"""R3a rerun of T4 on the full panel (survivors + companies that stopped trading); same pre-listed flags.
Insider buying: survivors only (cache/insider_purchases.csv covers today's universe companies; delisted names have none).

T4: value-trap flag candidates on punished names (pre-registered in research/3.5/T4_flags.md).

Run: PYTHONPATH=. .venv/bin/python research/3.5/scripts/T4_flags.py
Explores on dev, confirms on val; never reads hold-out signal months (evaluate.load refuses them; insider data cut at 2024).
"""
import json
import sys

import numpy as np
import pandas as pd

import R3a_common as RC
from pipeline import evaluate as ev
from pipeline.settings import CACHE

import os
LOG = os.environ.get("R3A_LOG", "1") == "1"
NUM = ["i_rev_growth", "i_d_om", "i_receivables_gap", "i_receivables_gap_raw", "i_impairment_ttm",
       "i_restructuring_ttm", "i_q_break", "c_revenue", "c_ocf", "c_capex", "c_sbc", "c_debt", "c_cash", "c_leases",
       "c_ebit", "q_total_assets", "d_dil_3y_pa"]


def features() -> pd.DataFrame:
    p = ev.eligible(ev.load("dev+val"))  # 2012-01..2023-12 signal months only
    for c in NUM:
        p[c] = pd.to_numeric(p[c], errors="coerce")
    p["ym"] = p.month.dt.to_period("M")
    cx = p.c_capex.abs()
    p["cx"] = cx
    p["cx_int"] = cx / p.c_revenue
    # lagged capex/revenue from the full (unfiltered) panel so lags exist even if the stock wasn't eligible then
    full = ev.load("dev+val")
    for c in ["c_capex", "c_revenue"]:
        full[c] = pd.to_numeric(full[c], errors="coerce")
    full["ym"] = full.month.dt.to_period("M")
    lag = full.set_index(["symbol", "ym"])[["c_capex", "c_revenue"]]
    for k in (12, 24):
        key = pd.MultiIndex.from_arrays([p.symbol, p.ym - k])
        l = lag.reindex(key)
        p[f"cx_l{k}"] = l.c_capex.abs().values
        p[f"cx_int_l{k}"] = (l.c_capex.abs() / l.c_revenue).values
    p["cx_int_3y"] = p[["cx_int", "cx_int_l12", "cx_int_l24"]].mean(axis=1, skipna=False)
    p["cx_int_sel"] = p[["cx_int", "cx_int_3y"]].max(axis=1)
    p["heavy"] = p.groupby("month").cx_int_sel.transform(lambda s: s >= s.quantile(0.75)) & p.cx_int_sel.notna()
    p["cx_growth"] = p.cx / p.cx_l12 - 1
    p["cx_minus_rev_g"] = p.cx_growth - p.i_rev_growth
    p["fcf_sbc"] = p.c_ocf - p.cx - p.c_sbc
    p["ocf_sbc"] = p.c_ocf - p.c_sbc
    p["funded_ratio"] = np.where(p.ocf_sbc > 0, p.cx / p.ocf_sbc, np.inf)
    p.loc[p.c_ocf.isna() | p.cx.isna() | p.c_sbc.isna(), "funded_ratio"] = np.nan
    p["net_debt"] = p.c_debt - p.c_cash.fillna(0)
    p["net_debt_l"] = p.net_debt + p.c_leases.fillna(0)
    p["fcf"] = p.c_ocf - p.cx
    p["runway_y"] = np.where(p.fcf < 0, p.c_cash / (-p.fcf), np.inf)
    p["accruals"] = (pd.to_numeric(p.c_ebit, errors="coerce") - p.c_ocf) / p.q_total_assets
    p["recv_gap_any"] = p.i_receivables_gap.fillna(p.i_receivables_gap_raw)
    for c in ["i_receivables_gap", "recv_gap_any", "accruals"]:
        p[c + "_top10"] = p.groupby("month")[c].transform(lambda s: s >= s.quantile(0.9)) & p[c].notna()
    return p


def flags(p: pd.DataFrame) -> dict:
    nd, ocf = p.net_debt, p.c_ocf
    fr, cg = p.funded_ratio, p.cx_minus_rev_g
    q1_red = fr > 1.0
    cg_red = cg > 0.20
    return {
        "1a capex heavy & funded red": p.heavy & q1_red,
        "1b capex heavy & capex growth > rev growth": p.heavy & (cg > 0),
        "1c capex heavy & capex growth red (>20pp)": p.heavy & cg_red,
        "1d capex heavy & (funded red or capex>rev growth)": p.heavy & (q1_red | (cg > 0)),
        "1e capex heavy & funded red & capex growth red": p.heavy & q1_red & cg_red,
        "2a rev growth<0 & d_om<0": (p.i_rev_growth < 0) & (p.i_d_om < 0),
        "2b rev growth<-5% & d_om<-2pp": (p.i_rev_growth < -0.05) & (p.i_d_om < -0.02),
        "3a FCF-SBC<0 & dilution>5%/yr": (p.fcf_sbc < 0) & (p.d_dil_3y_pa > 0.05),
        "3b FCF-SBC<0 & dilution>10%/yr": (p.fcf_sbc < 0) & (p.d_dil_3y_pa > 0.10),
        "4a net debt>3xOCF or OCF<=0 & net debt>0": ((ocf > 0) & (nd > 3 * ocf)) | ((ocf <= 0) & (nd > 0)),
        "4b net debt>5xOCF or OCF<=0 & net debt>0": ((ocf > 0) & (nd > 5 * ocf)) | ((ocf <= 0) & (nd > 0)),
        "4c 4a incl. leases": ((ocf > 0) & (p.net_debt_l > 3 * ocf)) | ((ocf <= 0) & (p.net_debt_l > 0)),
        "5a receivables gap top decile": p.i_receivables_gap_top10,
        "5b receivables gap top decile (incl. acq-blanked raw)": p.recv_gap_any_top10,
        "5c receivables top decile & gap>20pp": p.i_receivables_gap_top10 & (p.i_receivables_gap > 0.20),
        "6a short history (too new or since listing)": p.d_dil_source.isin(["too new", "SEC quarterly, since listing"]),
        "6b too new only": p.d_dil_source.eq("too new"),
        "7a impairment>5% rev": p.i_impairment_ttm / p.c_revenue > 0.05,
        "7b restructuring>5% rev": p.i_restructuring_ttm / p.c_revenue > 0.05,
        "7c impairment or restructuring>5% rev": (p.i_impairment_ttm / p.c_revenue > 0.05) | (p.i_restructuring_ttm / p.c_revenue > 0.05),
        "9a runway<1.5y (FCF<0)": (p.fcf < 0) & (p.runway_y < 1.5),
        "9b runway<1y (FCF<0)": (p.fcf < 0) & (p.runway_y < 1.0),
        "10 accruals top decile": p.accruals_top10,
        "11 fresh revenue break < -10pp": p.i_q_break < -0.10,
    }


def evaluate_flag(t: pd.DataFrame, m: pd.Series) -> dict:
    m = m.fillna(False).astype(bool)
    out = {"n": len(t), "n_flag": int(m.sum()), "share_flag": round(float(m.mean()), 3),
           "names_flag": int(t[m].symbol.nunique())}
    for o in ["x_12m", "x_24m"]:
        g = ev.group_outcome(t, m, o)
        a = t[m].groupby("month")[o].mean()
        b = t[~m].groupby("month")[o].mean()
        d = (a - b).dropna()
        yr = d.groupby(d.index.year).mean()
        tt = yr.mean() / (yr.std(ddof=1) / np.sqrt(len(yr))) if len(yr) > 2 else np.nan
        kept = t[~m][o]
        # robust versions: tail-share gap and median gap per month, yearly t (right skew dominates means)
        tl = (t[m].groupby("month")[o].apply(lambda s: (s < -0.3).mean())
              - t[~m].groupby("month")[o].apply(lambda s: (s < -0.3).mean())).dropna()
        tly = tl.groupby(tl.index.year).mean()
        md = (t[m].groupby("month")[o].median() - t[~m].groupby("month")[o].median()).dropna()
        mdy = md.groupby(md.index.year).mean()
        ty = lambda y: None if len(y) <= 2 or y.std(ddof=1) == 0 else round(float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), 2)
        out[o] = {"mean_flag": g["mean_in"], "mean_unflag": g["mean_out"], "diff": g["diff"],
                  "median_flag": g["median_in"], "median_unflag": round(float(kept.median()), 4),
                  "tail_flag": g["share_in_lose_30pct"], "tail_unflag": round(float((kept < -0.30).mean()), 3),
                  "months": g["months"], "t_yearly": None if np.isnan(tt) else round(float(tt), 2),
                  "years_flag_worse": f"{int((yr < 0).sum())}/{len(yr)}",
                  "monthly_tail_gap": round(float(tl.mean()), 3) if len(tl) else None, "t_tail_gap": ty(tly),
                  "monthly_median_gap": round(float(md.mean()), 3) if len(md) else None, "t_median_gap": ty(mdy)}
    win = t.x_12m >= t.x_12m.quantile(0.9)
    out["winners_removed"] = int((m & win).sum())
    out["winners_total"] = int(win.sum())
    out["share_of_winners_removed"] = round(float((m & win).sum() / win.sum()), 3)
    return out


def insider_flags(t: pd.DataFrame) -> dict:
    d = pd.read_csv(CACHE / "insider_purchases.csv", parse_dates=["date"])
    d = d[d.date < "2024-01-01"]  # never read hold-out-period trades
    od = d.RPTOWNER_RELATIONSHIP.fillna("").str.contains("Officer|Director", case=False)
    d = d[od & ~d.routine.astype(bool) & (d.value >= 25000)]
    rows = []
    for m in sorted(t.month.unique()):
        r = d[(d.date > m - pd.Timedelta(days=182)) & (d.date <= m)]
        g = r.groupby("cik").RPTOWNERCIK.nunique()
        rows.append(pd.DataFrame({"cik": g.index, "month": m, "buyers": g.values}))
    b = pd.concat(rows) if rows else pd.DataFrame(columns=["cik", "month", "buyers"])
    t = t.merge(b, on=["cik", "month"], how="left")
    t["buyers"] = t.buyers.fillna(0)
    return t, {"8a insider buying >=1 buyer": t.buyers >= 1, "8b insider buying >=2 buyers": t.buyers >= 2}


def main():
    p = features()
    punished = p[p.excess_decline <= -0.25]
    res = {}
    for per, (lo, hi) in [("dev", ev.PERIODS["dev"]), ("val", ev.PERIODS["val"])]:
        t = punished[(punished.month >= lo) & (punished.month <= hi)].reset_index(drop=True)
        res[per] = {"base": {"n": len(t), "mean_x12": round(float(t.groupby("month").x_12m.mean().mean()), 4),
                             "tail_x12": round(float((t.x_12m < -0.3).mean()), 3),
                             "heavy_share": round(float(t.heavy.mean()), 3), "delisted_rows": int(t.delisted.sum()),
                             "delisted_names": int(t[t.delisted].symbol.nunique())}}
        for name, m in flags(t).items():
            r = evaluate_flag(t, m)
            res[per][name] = r
            LOG and ev.log_variant("3.4 value-trap flags (punished names)", name + RC.variant_suffix(), per, r, agent=RC.AGENT)
        # insider: 2020-07 onwards only (data starts 2020)
        ti = t[(t.month >= "2020-07-01") & ~t.delisted].reset_index(drop=True)   # insider data: survivors only
        ti, fl = insider_flags(ti)
        res[per]["insider_base"] = {"n": len(ti), "months": int(ti.month.nunique())}
        for name, m in fl.items():
            r = evaluate_flag(ti, m)
            res[per][name] = r
            LOG and ev.log_variant("3.4 insider buying (punished survivors only, 2020-07+)", name + RC.variant_suffix(), per, r, agent=RC.AGENT)
    from pathlib import Path
    out = Path(RC.SCR) / f"r3a_t4_results_{RC.TAG}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, default=str)[:200], "... written", out)


if __name__ == "__main__":
    sys.exit(main())
