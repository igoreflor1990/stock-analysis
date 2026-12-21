"""R3a rerun (full panel incl. companies that stopped trading). Copy of T3_common with R3a logging and caches.

T3 shared preparation: eligible rows, USD-converted yields, Cheap measures, percentile ranks, component scores.

Uses only evaluate.load('dev'|'val'); hold-out never touched. FX fetched up to 2023-12 only.
"""
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import R3a_common as RC
from pipeline import evaluate as ev

FX_CACHE = Path(os.environ.get("T3_FX_CACHE", "/private/tmp/claude-501/s/807778857753/scratchpad/t3_fx.pkl"))
# ticker, True if quote is USD per unit of currency (else units of currency per USD)
FX = {"EUR": ("EURUSD=X", True), "GBP": ("GBPUSD=X", True), "CNY": ("CNY=X", False), "JPY": ("JPY=X", False),
      "TWD": ("TWD=X", False), "SEK": ("SEK=X", False), "CAD": ("CAD=X", False), "BRL": ("BRL=X", False),
      "KRW": ("KRW=X", False), "INR": ("INR=X", False)}


def fx_table() -> pd.DataFrame:
    """Month-end USD per unit of each currency, 2011-12 .. 2023-12."""
    if FX_CACHE.exists():
        return pd.read_pickle(FX_CACHE)
    import yfinance as yf
    out = {}
    for c, (t, usd_per) in FX.items():
        h = yf.Ticker(t).history(start="2011-12-01", end="2024-01-01", auto_adjust=False)["Close"]
        h.index = h.index.tz_localize(None)
        m = h.resample("BME").last()
        out[c] = m if usd_per else 1.0 / m
    df = pd.DataFrame(out)
    df["USD"] = 1.0
    FX_CACHE.parent.mkdir(parents=True, exist_ok=True)
    df.to_pickle(FX_CACHE)
    return df


def _ind_gap(df: pd.DataFrame, col: str, min_others: int = 3) -> pd.Series:
    """Value minus the industry median of the other eligible stocks that month (NaN if < min_others)."""
    out = pd.Series(np.nan, index=df.index)
    for _, g in df[["month", "industry", col]].dropna().groupby(["month", "industry"]):
        a = g[col].values
        if len(a) - 1 < min_others:
            continue
        med = np.array([np.median(np.delete(a, i)) for i in range(len(a))])
        out.loc[g.index] = a - med
    return out


def pct(df: pd.DataFrame, col: str) -> pd.Series:
    """Percentile rank (0..1) across the eligible universe in each month."""
    return df.groupby("month")[col].rank(pct=True)


INTACT_CHANGE = ["i_d_rev_growth", "i_d_gm", "i_d_om", "i_d_fcf_sbc_m", "i_d_oe_m", "i_q_break",
                 "i_billings_growth_gap", "i_rpo_growth_gap", "neg_receivables_gap"]
INTACT_LEVEL = ["i_rev_growth", "i_om_now", "i_fcf_sbc_m_now"]


def prepare(period: str) -> pd.DataFrame:
    cache = FX_CACHE.parent / f"r3a_t3_prep_{period}_{RC.TAG}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    p = _prepare(period)
    p.to_pickle(cache)
    return p


def _prepare(period: str) -> pd.DataFrame:
    p = ev.eligible(ev.load(period)).copy()
    for c in p.columns:
        if c[:2] in ("i_", "q_", "c_", "d_") and p[c].dtype == object and c not in ("c_currency", "c_debt_how", "d_dil_source"):
            conv = pd.to_numeric(p[c], errors="coerce")
            if conv.notna().sum() >= p[c].notna().sum() * 0.99:
                p[c] = conv.astype(float)
    stale = (p.month - pd.to_datetime(p.c_balance_date)).dt.days > 456
    p = p[~stale.fillna(True) | p.c_balance_date.isna()].copy()
    p["c_currency"] = p.c_currency.replace({"AFN": "USD"})
    fx = fx_table()
    p["fx"] = [fx.at[m, c] if c in fx.columns and m in fx.index else (1.0 if c == "USD" else np.nan)
               for m, c in zip(p.month, p.c_currency.fillna("USD"))]
    for c in ["ebit", "gross_profit", "ocf", "capex", "sbc", "debt", "cash", "revenue"]:
        p[f"u_{c}"] = p[f"c_{c}"].astype(float) * p.fx
    p["ev"] = p.mcap + p.u_debt.fillna(0) - p.u_cash.fillna(0)
    p.loc[p.ev <= 0, "ev"] = np.nan
    p["ebit_ev"] = p.u_ebit / p.ev
    p["fcfsbc_ev"] = (p.u_ocf - p.u_capex.abs() - p.u_sbc) / p.ev
    # growth-adjusted EV/GP: residual of log(EV/GP) on revenue growth (winsorised 1–99%), fitted per month
    p["evgp_resid"] = np.nan
    ok = (p.u_gross_profit > 0) & p.ev.notna() & p.i_rev_growth.notna()
    for m, g in p[ok].groupby("month"):
        y = np.log(g.ev / g.u_gross_profit)
        x = g.i_rev_growth.clip(*g.i_rev_growth.quantile([0.01, 0.99]))
        b, a = np.polyfit(x, y, 1)
        p.loc[g.index, "evgp_resid"] = y - (a + b * x)
    p["cheap_evgp"] = -p.evgp_resid             # higher = cheaper vs growth peers
    p["neg_receivables_gap"] = -p.i_receivables_gap
    p["neg_receivables_gap_raw"] = -p.i_receivables_gap_raw
    p["neg_gm_stdev"] = -p.q_gm_stdev
    for c in ["d_dil_3y_pa", "d_dil_1y", "d_dil_latest_q_yoy"]:
        p["neg_" + c] = -p[c]
    p["neg_excess_decline"] = -p.excess_decline
    p["punished"] = p.excess_decline <= -0.25
    # industry-relative versions
    for c in ["ebit_ev", "fcfsbc_ev", "cheap_evgp"]:
        p[c + "_ind"] = _ind_gap(p, c)
    # no-acquisition-rule versions of growth parts
    for c in ["i_d_rev_growth", "i_q_break", "i_billings_growth_gap", "i_rpo_growth_gap"]:
        p[c + "_norule"] = p[c].where(p[c].notna(), p.get(c + "_raw"))
    p["neg_receivables_gap_norule"] = p.neg_receivables_gap.where(p.neg_receivables_gap.notna(), p.neg_receivables_gap_raw)
    return p


def add_pcts(p: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        p["r_" + c] = pct(p, c)
    return p


def mean_avail(p, cols, weights=None, neutral=False):
    m = p[cols].copy()
    if neutral:
        m = m.fillna(0.5)
    w = pd.Series(weights if weights is not None else [1.0] * len(cols), index=cols)
    num = (m * w).sum(axis=1, min_count=1)
    den = m.notna().mul(w).sum(axis=1)
    return (num / den).where(den > 0)


def cheap_composite(p: pd.DataFrame, mode: str) -> pd.Series:
    """mode U (universe), R (industry-relative), B (50/50). EBIT/EV slot → EV/GP residual for negative-EBIT firms."""
    def slots(sfx):
        e = pct(p, "ebit_ev" + sfx)
        g = pct(p, "cheap_evgp" + sfx)
        e = e.where(~(p.u_ebit <= 0) | g.isna(), g)
        f = pct(p, "fcfsbc_ev" + sfx)
        return pd.concat([e, f], axis=1).mean(axis=1)
    if mode == "U":
        return slots("")
    if mode == "R":
        return slots("_ind")
    return pd.concat([slots(""), slots("_ind")], axis=1).mean(axis=1)


def components(p: pd.DataFrame, neutral=False) -> pd.DataFrame:
    rc = ["r_" + c for c in INTACT_CHANGE]
    p = add_pcts(p, INTACT_CHANGE + ["neg_excess_decline", "q_gp_to_op_assets", "neg_gm_stdev", "neg_d_dil_3y_pa"])
    p["S_punished"] = p.r_neg_excess_decline
    p["S_intact"] = mean_avail(p, rc, neutral=neutral)
    p["S_cheap"] = cheap_composite(p, "B")
    p["S_quality"] = mean_avail(p, ["r_q_gp_to_op_assets", "r_neg_gm_stdev"], weights=[0.75, 0.25], neutral=neutral)
    p["S_dilution"] = p.r_neg_d_dil_3y_pa
    return p


COMP = ["S_punished", "S_intact", "S_cheap", "S_quality", "S_dilution"]


def evaluate_signal(df, sig, question, variant, period, outcome="x_12m", log=True, min_n=15):
    r = ev.ic(df, sig, outcome, min_n=min_n)
    s = ev.spread(df, sig, outcome, min_n=min_n)
    n = int(df[[sig, outcome]].dropna().shape[0])
    monthly = []
    for m, g in df.dropna(subset=[sig, outcome]).groupby("month"):
        if len(g) >= min_n:
            monthly.append(g[sig].rank().corr(g[outcome].rank()))
    res = {"mean_ic": r.get("mean_ic"), "t_yearly": r.get("t_yearly"), "months": r.get("months"),
           "share_pos_months": round(float(np.mean(np.array(monthly) > 0)), 2) if monthly else None,
           "by_year": r.get("by_year"), "q_spread": s.get("top_minus_bottom"), "quintiles": s.get("quintile_mean"),
           "n_obs": n, "outcome": outcome}
    if log:
        ev.log_variant(question, variant + RC.variant_suffix(), period, res, agent=RC.AGENT)
    return res


def ic_diff(df, a, b, outcome="x_12m", min_n=15):
    """Monthly IC(a) − IC(b) on the common sample; mean and yearly-block t."""
    d = df.dropna(subset=[a, b, outcome])
    rows = []
    for m, g in d.groupby("month"):
        if len(g) >= min_n:
            ra = g[a].rank().corr(g[outcome].rank())
            rb = g[b].rank().corr(g[outcome].rank())
            rows.append((m, ra - rb))
    s = pd.Series(dict(rows))
    if s.empty:
        return {}
    y = s.groupby(s.index.year).mean()
    t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
    return {"diff": round(float(s.mean()), 4), "t_yearly": round(float(t), 2) if pd.notna(t) else None,
            "share_pos_months": round(float((s > 0).mean()), 2), "months": len(s)}


def fmt(r):
    return (f"IC {r['mean_ic']:+.3f} t {r['t_yearly'] if r['t_yearly'] is not None else float('nan'):.2f} "
            f"pos {r['share_pos_months']} Q5-Q1 {r['q_spread']:+.3f} n {r['n_obs']}") if r.get("mean_ic") is not None else "n/a"
