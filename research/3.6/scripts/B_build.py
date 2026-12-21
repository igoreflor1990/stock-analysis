"""Team B (T-value): point-in-time valuation features — own-history discounts, reverse-DCF implied growth, peers.

Reads panel_full.pkl and drops every signal month after 2023-12 immediately. Own-history statistics use only the
company's earlier panel months (t-36..t-1, all panel rows of the company, eligible or not). FX as in T3_common.
Output: cache/history/tournament/B_features.pkl (index = panel index, so it joins harness.frame()).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "3.5" / "scripts"))
from T3_common import fx_table  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402

OUT = ev.H / "tournament" / "B_features.pkl"
R, GT, K = 0.09, 0.03, 0.30   # discount rate, terminal growth, long-run cash flow as share of gross profit


def ev_gp_for_growth(g: float) -> float:
    """EV/GP implied by growth g for 5 years, linear fade to GT by year 10, terminal at GT, discount R."""
    cf, pv = K, 0.0
    for t in range(1, 11):
        gt = g if t <= 5 else g + (GT - g) * (t - 5) / 5
        cf *= 1 + gt
        pv += cf / (1 + R) ** t
    pv += cf * (1 + GT) / (R - GT) / (1 + R) ** 10
    return pv


G_GRID = np.linspace(-0.30, 1.20, 1501)
M_GRID = np.array([ev_gp_for_growth(g) for g in G_GRID])


def implied_growth(m: pd.Series) -> pd.Series:
    out = np.interp(m.values, M_GRID, G_GRID)
    out = np.where(m.isna() | (m <= 0), np.nan, out)
    return pd.Series(out, index=m.index)


def wide(p, col):
    return p.pivot(index="month", columns="symbol", values=col)


def back(p, w):
    s = w.stack(future_stack=True)
    return pd.Series(s.reindex(pd.MultiIndex.from_arrays([p.month, p.symbol])).values, index=p.index)


def own_hist(p, col, win, minp):
    w = wide(p, col)
    med = w.shift(1).rolling(win, min_periods=minp).median()
    return back(p, med)


def lag(p, col, k):
    return back(p, wide(p, col).shift(k))


def main():
    p = pd.read_pickle(ev.H / "panel_full.pkl")
    p = p[p.month <= "2023-12-31"].copy()          # never read later signal months
    assert not p.duplicated(["symbol", "month"]).any()
    for c in ["c_revenue", "c_gross_profit", "c_ebit", "c_ocf", "c_capex", "c_sbc", "c_debt", "c_cash",
              "i_rev_growth", "i_d_gm", "i_gm_now", "d_dil_3y_pa", "i_d_rev_growth", "i_d_om", "i_om_now",
              "q_gp_to_op_assets"]:
        p[c] = pd.to_numeric(p[c], errors="coerce").astype(float)
    stale = (p.month - pd.to_datetime(p.c_balance_date)).dt.days > 456
    p["c_currency"] = p.c_currency.replace({"AFN": "USD"})
    fx = fx_table()
    p["fx"] = [fx.at[m, c] if c in fx.columns and m in fx.index else (1.0 if c == "USD" else np.nan)
               for m, c in zip(p.month, p.c_currency.fillna("USD"))]
    for c in ["revenue", "gross_profit", "ebit", "ocf", "capex", "sbc", "debt", "cash"]:
        p[f"u_{c}"] = p[f"c_{c}"] * p.fx
        p.loc[stale.fillna(True) & p.c_balance_date.notna(), f"u_{c}"] = np.nan
    p["ev"] = p.mcap + p.u_debt.fillna(0) - p.u_cash.fillna(0)
    p.loc[p.ev <= 0, "ev"] = np.nan
    p["l_evs"] = np.log(p.ev / p.u_revenue.where(p.u_revenue > 0))
    p["l_evgp"] = np.log(p.ev / p.u_gross_profit.where(p.u_gross_profit > 0))
    p["y_ebit"] = p.u_ebit / p.ev
    p["y_fcfsbc"] = (p.u_ocf - p.u_capex.abs() - p.u_sbc) / p.ev
    p["y_pe"] = 0.79 * p.u_ebit / p.mcap
    p["l_pgp"] = np.log(p.mcap / p.u_gross_profit.where(p.u_gross_profit > 0))
    p["netcash_share"] = (p.u_cash - p.u_debt.fillna(0)) / p.mcap

    feats = pd.DataFrame(index=p.index)
    for c in ["l_evs", "l_evgp", "y_ebit", "y_fcfsbc", "y_pe", "ev", "l_pgp", "netcash_share"]:
        feats[c] = p[c]
    feats["oh3_l_pgp"] = p.l_pgp - own_hist(p, "l_pgp", 36, 24)
    feats["oh3m12_l_pgp"] = p.l_pgp - own_hist(p, "l_pgp", 36, 12)   # shorter minimum history (from 2013)
    for win, minp, tag in [(36, 24, "3"), (60, 36, "5")]:
        for c in ["l_evs", "l_evgp", "y_ebit", "y_fcfsbc", "y_pe"]:
            med = own_hist(p, c, win, minp)
            feats[f"oh{tag}_{c}"] = p[c] - med        # multiples: negative = cheaper; yields: positive = cheaper
            feats[f"med{tag}_{c}"] = med
    # cheapness orientation: higher = cheaper than own history
    for tag in ["3", "5"]:
        for c in ["l_evs", "l_evgp"]:
            feats[f"ch{tag}_{c}"] = -feats[f"oh{tag}_{c}"]
        for c in ["y_ebit", "y_fcfsbc", "y_pe"]:
            feats[f"ch{tag}_{c}"] = feats[f"oh{tag}_{c}"]

    # reverse DCF on EV/GP; delivered GP growth as filed (local currency, so FX does not distort growth)
    feats["evgp"] = np.exp(p.l_evgp)
    feats["g_impl"] = implied_growth(feats.evgp)
    gp = p.c_gross_profit.where(p.c_gross_profit > 0)
    p["gp_local"] = gp
    gp12, gp36 = lag(p, "gp_local", 12), lag(p, "gp_local", 36)
    g1_alt = (1 + p.i_rev_growth) * p.i_gm_now / (p.i_gm_now - p.i_d_gm) - 1
    feats["g_del1"] = (gp / gp12 - 1).where(gp12.notna(), g1_alt)
    feats["g_del3"] = (gp / gp36) ** (1 / 3) - 1
    feats["gap1"] = feats.g_del1.clip(-0.5, 1.5) - feats.g_impl
    feats["gap3"] = feats.g_del3.clip(-0.5, 1.5) - feats.g_impl
    # FCF-based reverse DCF: implied growth of (FCF-SBC) itself, K=1 equivalent -> EV/(FCF-SBC) / K scaling
    fcf = p.u_ocf - p.u_capex.abs() - p.u_sbc
    feats["g_impl_fcf"] = implied_growth(K * p.ev / fcf.where(fcf > 0))

    for c in ["i_rev_growth", "i_d_gm", "d_dil_3y_pa", "i_d_rev_growth", "i_d_om", "i_om_now", "q_gp_to_op_assets",
              "i_gm_now", "excess_decline", "ret_12m", "spy_12m", "i_acquisition_distorted"]:
        feats[c] = p[c]
    # the business vs its own history: growth and margins now vs own 3y median (earlier months only)
    for c in ["i_rev_growth", "i_gm_now", "i_om_now"]:
        p[c + "_w"] = p[c].clip(-1, 3)
        feats["med3_" + c] = own_hist(p, c + "_w", 36, 24)
    feats = feats.replace([np.inf, -np.inf], np.nan)
    feats["symbol"], feats["month"], feats["industry"] = p.symbol, p.month, p.industry
    OUT.parent.mkdir(parents=True, exist_ok=True)
    feats.to_pickle(OUT)
    print(feats.shape)
    print(feats.describe().T[["count", "mean", "50%"]].round(3).to_string())


if __name__ == "__main__":
    main()
