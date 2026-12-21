"""R3c shared code: R2b's historical Opportunity Index and portfolio simulation, rerun on the full panel
(survivors + companies that stopped trading, symbols '<TICKER>.DL').

Changes from R2b_common:
- evaluate.load reads panel_full.pkl; T3 preparation is cached under its own name (r3c_prep_<period>.pkl) so the
  survivors-only T3/R2b caches are never reused.
- 3-month volatility is recomputed from delisted_panel.daily_prices() (survivors + .DL), cut at 2023-12-31, with T2's
  definition (63-day stdev of daily adjusted-close returns × √252, at the panel row's date).
- SPY drawdown from daily_prices() (cut 2023-12-31).
- Insider purchases cover current-universe companies only: delisted names get NaN (not available), not 0.
- Exit-penalty modes (0 / −30% default / −100%) for bankruptcies and unexplained exits, recomputed from the panel's
  forward returns; per-portfolio delisted contribution; +100% cap per stock as a robustness line.
Hold-out signal months are never read; outcomes of 2022–23 signals run into 2024–25 as evaluate.load builds them.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import T3_common as t3  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402
from pipeline import score  # noqa: E402
from pipeline.delisted_panel import BAD_EXITS, PERF_DELIST, daily_prices  # noqa: E402
from pipeline.settings import CACHE, config  # noqa: E402

CUT = pd.Timestamp("2023-12-31")
SCORED = ["S_intact", "S_cheap", "S_quality", "S_dilution"]  # historically computable components carrying weight
SCRATCH = t3.FX_CACHE.parent
_PX = None


def px() -> pd.DataFrame:
    """Daily prices (survivors + .DL), cut at 2023-12-31 for everything signal-side."""
    global _PX
    if _PX is None:
        d = daily_prices()
        _PX = d[d.index <= CUT]
    return _PX


def prepare(period: str) -> pd.DataFrame:
    cache = SCRATCH / f"r3c_prep_{period}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    p = t3._prepare(period)
    p.to_pickle(cache)
    return p


def vol_3m(rows: pd.DataFrame) -> pd.Series:
    """T2 definition, all symbols, values at each row's date (prices on or before that date only)."""
    cache = SCRATCH / "r3c_vol3m.pkl"
    if cache.exists():
        f = pd.read_pickle(cache)
    else:
        adj = px()["Adj Close"]
        r = adj.pct_change(fill_method=None)
        v63 = r.rolling(63).std() * np.sqrt(252)
        f = v63.stack(future_stack=True).rename("vol_3m")
        f.index.names = ["date", "symbol"]
        f = f.dropna().reset_index()
        f.to_pickle(cache)
    out = rows[["symbol", "date"]].merge(f, on=["date", "symbol"], how="left")
    return pd.Series(out.vol_3m.values, index=rows.index)


def _insider_buyers(months) -> pd.DataFrame:
    c = config()["insider_buying"]
    d = pd.read_csv(CACHE / "insider_purchases.csv", parse_dates=["date"])
    d = d[d.date <= CUT]
    od = d.RPTOWNER_RELATIONSHIP.fillna("").str.contains("Officer|Director", case=False)
    d = d[od & ~d.routine.astype(bool) & (d.value >= c["min_value_usd"])]
    rows = []
    for m in months:
        r = d[(d.date > m - pd.Timedelta(days=c["window_days"])) & (d.date <= m)]
        g = r.groupby("cik").RPTOWNERCIK.nunique()
        rows.append(pd.DataFrame({"cik": g.index.astype(int), "month": m, "insider_buyers": g.values}))
    return pd.concat(rows)


KEEP = ["symbol", "month", "date", "cik", "industry", "excess_decline", "x_12m", "x_24m", "i_acquisition_distorted",
        "d_dil_source", "delisted", "exit_reason", "fwd_12m", "fwd_12m_spy", "fwd_24m", "fwd_24m_spy",
        "fwd_12m_ended", "fwd_24m_ended"]


def measures(period: str) -> pd.DataFrame:
    """Eligible rows with the measure columns named as config.toml [score] expects."""
    p = prepare(period).copy()
    assert p.month.max() <= CUT
    out = p[KEEP].copy()
    out["delisted"] = out.delisted.fillna(False).astype(bool)
    out["excess"] = p.excess_decline
    for a, b in {"d_rev_growth": "i_d_rev_growth", "d_gm": "i_d_gm", "d_om": "i_d_om", "d_oe_m": "i_d_oe_m",
                 "q_break": "i_q_break", "billings_growth_gap": "i_billings_growth_gap",
                 "rpo_growth_gap": "i_rpo_growth_gap", "receivables_gap": "i_receivables_gap",
                 "ebit_yield": "ebit_ev", "fcf_sbc_yield": "fcfsbc_ev", "ebit_yield_relative": "ebit_ev_ind",
                 "fcf_sbc_yield_relative": "fcfsbc_ev_ind", "evgp_resid": "evgp_resid",
                 "gp_to_op_assets": "q_gp_to_op_assets", "gm_stdev": "q_gm_stdev", "dil_3y_pa": "d_dil_3y_pa"}.items():
        out[a] = pd.to_numeric(p[b], errors="coerce")
    out["dil_too_new"] = p.d_dil_source.eq("too new")
    # insider buyers: from signal month 2020-07; 0 when none; NaN before, and NaN for delisted names (not covered)
    ins_months = sorted(m for m in out.month.unique() if m >= pd.Timestamp("2020-07-01"))
    out["insider_buyers"] = np.nan
    if ins_months:
        b = _insider_buyers(ins_months)
        cik = pd.to_numeric(out.cik, errors="coerce")
        key = pd.MultiIndex.from_arrays([cik, out.month])
        s = b.set_index(["cik", "month"]).insider_buyers
        vals = s.reindex(key).values
        m = ((out.month >= pd.Timestamp("2020-07-01")) & ~out.delisted).values
        out.loc[m, "insider_buyers"] = np.nan_to_num(vals[m].astype(float), nan=0.0)
    out["vol_3m"] = vol_3m(out)
    out["punished"] = out.excess_decline <= config()["punished"]["gate_excess_decline_max"]
    return out.reset_index(drop=True)


def index_month(g: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    """score.index logic for one month's eligible universe, with optional component-weight overrides."""
    cfg = config()["score"]
    comps = {}
    for comp, spec in cfg["components"].items():
        s = score.component(g, {m: (v[0], bool(v[1])) for m, v in spec["measures"].items()})
        flag = spec.get("neutral_when_missing_flag")
        if flag and flag in g:
            s = s.copy()
            s[g[flag].fillna(False).astype(bool) & s.isna()] = 50.0
        comps["S_" + comp] = s
    out = pd.DataFrame(comps, index=g.index)
    w = pd.Series({"S_" + c: s["weight"] for c, s in cfg["components"].items()}, dtype=float)
    if weights:
        for k, v in weights.items():
            w["S_" + k] = v
    present = out[w.index].notna()
    out["index"] = (out[w.index].fillna(0) * w).sum(axis=1) / (present * w).sum(axis=1)
    out["enough_data"] = out[SCORED].notna().all(axis=1)
    return out


_MEAS = {}


def build(period: str, weights: dict | None = None, check_default: bool = False) -> pd.DataFrame:
    if period not in _MEAS:
        _MEAS[period] = measures(period)
    d = _MEAS[period].copy()
    parts = []
    for m, g in d.groupby("month"):
        r = index_month(g, weights)
        if check_default and weights is None:  # identical to pipeline/score.index on the same frame
            ref = score.index(g)
            assert np.allclose(ref["index"].fillna(-1), r["index"].fillna(-1)), m
        parts.append(r)
    s = pd.concat(parts)
    d = d.join(s)
    d["gated"] = d.punished & d.enough_data
    # high volatility: top fifth of 3-month vol within that month's punished names
    d["vol_rank_pun"] = d[d.punished].groupby("month").vol_3m.rank(pct=True)
    d["high_vol"] = d.vol_rank_pun > 0.8
    d["acq"] = d.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
    return d


def with_penalty(d: pd.DataFrame, mode: str) -> pd.DataFrame:
    """Recompute x_12m / x_24m for bankruptcies and unexplained exits inside the window.

    mode 'p30' = panel default (−30% on exit, Shumway 1997); 'p0' = no penalty; 'p100' = total loss (−100%, nothing
    reinvested in SPY). Acquisitions and take-privates are unchanged in every mode.
    """
    if mode == "p30":
        return d
    d = d.copy()
    bad = d.exit_reason.isin(BAD_EXITS)
    for h in ["12m", "24m"]:
        m = bad & d[f"fwd_{h}_ended"].fillna(False).astype(bool) & d[f"fwd_{h}"].notna()
        if mode == "p0":
            f = (1 + d.loc[m, f"fwd_{h}"]) / (1 - PERF_DELIST) - 1
        elif mode == "p100":
            f = pd.Series(-1.0, index=d.index[m])
        else:
            raise ValueError(mode)
        d.loc[m, f"x_{h}"] = f - d.loc[m, f"fwd_{h}_spy"]
    return d


def spy_drawdown() -> pd.Series:
    """SPY close vs trailing 252-day high, at each month-end, prices cut at 2023-12-31."""
    s = px()[("Adj Close", "SPY")].dropna()
    dd = s / s.rolling(252, min_periods=150).max() - 1
    return dd.resample("BME").last()


def _yt(x):
    y = x.groupby(x.index.year).mean()
    return round(float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), 2) if len(y) > 2 else None


def simulate(d: pd.DataFrame, select: pd.Series, n: int, rank_col: str = "index", outcome: str = "x_12m",
             cap: float | None = None) -> tuple:
    """Each month take the top n of the selected rows by rank_col; cohort = mean outcome. Returns stats + series.

    cap: if set, each stock's outcome (and the benchmarks') is capped at this value (robustness line only).
    """
    if cap is not None:
        d = d.assign(**{outcome: d[outcome].clip(upper=cap)})
    sel = d[select & d[rank_col].notna()]
    picks = sel.sort_values(rank_col, ascending=False).groupby("month").head(n)
    pv = picks.dropna(subset=[outcome])
    coh = pv.groupby("month")[outcome].mean()
    cnt = picks.groupby("month").size()
    knife = pv.groupby("month")[outcome].apply(lambda x: (x < -0.30).mean())
    uni = d.groupby("month")[outcome].mean()
    pun = d[d.punished].groupby("month")[outcome].mean()
    sets = picks.groupby("month").symbol.apply(set)
    months = sorted(sets.index)
    turn = [1 - len(sets[b] & sets[a]) / len(sets[b]) for a, b in zip(months[:-1], months[1:]) if len(sets[b])]
    j = pd.concat([coh, uni.reindex(coh.index), pun.reindex(coh.index)], axis=1, keys=["c", "u", "p"])
    dl = pv[pv.delisted]
    bad = dl.exit_reason.isin(BAD_EXITS)
    return {
        "months": int(len(coh)), "avg_names": round(float(cnt.mean()), 1), "min_names": int(cnt.min()),
        "mean": round(float(coh.mean()), 4), "median": round(float(coh.median()), 4),
        "share_beat_spy": round(float((coh > 0).mean()), 3), "t_yearly": _yt(coh),
        "worst": round(float(coh.min()), 4), "worst_month": str(coh.idxmin().date()), "best": round(float(coh.max()), 4),
        "knife_share": round(float(knife.mean()), 3), "turnover": round(float(np.mean(turn)), 3) if turn else None,
        "uni_mean": round(float(j.u.mean()), 4), "pun_mean": round(float(j.p.mean()), 4),
        "vs_uni": round(float((j.c - j.u).mean()), 4), "vs_uni_t": _yt(j.c - j.u),
        "share_beat_uni": round(float((j.c > j.u).mean()), 3),
        "vs_pun": round(float((j.c - j.p).mean()), 4), "vs_pun_t": _yt(j.c - j.p),
        "share_beat_pun": round(float((j.c > j.p).mean()), 3),
        "median_stock": round(float(pv[outcome].median()), 4),
        # delisted contribution
        "dl_share_holdings": round(float(pv.delisted.mean()), 3),
        "dl_distinct": int(dl.symbol.nunique()),
        "dl_mean": round(float(dl[outcome].mean()), 4) if len(dl) else None,
        "survivor_mean": round(float(pv[~pv.delisted][outcome].mean()), 4),
        "dl_bad_exit_share_holdings": round(float(pv.exit_reason.isin(BAD_EXITS).mean()), 4),
        "dl_bad_exit_distinct": int(dl[bad].symbol.nunique()),
        "dl_bad_mean": round(float(dl[bad][outcome].mean()), 4) if bad.any() else None,
        "dl_acq_mean": round(float(dl[~bad][outcome].mean()), 4) if (~bad).any() else None,
        "by_year": {int(k): round(float(v), 3) for k, v in coh.groupby(coh.index.year).mean().items()},
    }, coh, picks


def bench(d: pd.DataFrame, outcome: str = "x_12m") -> dict:
    out = {}
    for name, m in {"universe": pd.Series(True, index=d.index), "punished": d.punished, "gated": d.gated}.items():
        dd = d[m].dropna(subset=[outcome])
        s = dd.groupby("month")[outcome].mean()
        kn = dd.groupby("month")[outcome].apply(lambda x: (x < -0.30).mean())
        out[name] = {"mean": round(float(s.mean()), 4), "median": round(float(s.median()), 4),
                     "share_beat_spy": round(float((s > 0).mean()), 3), "t_yearly": _yt(s),
                     "worst": round(float(s.min()), 4), "knife_share": round(float(kn.mean()), 3),
                     "avg_names": round(float(d[m].groupby("month").size().mean()), 1),
                     "dl_share": round(float(dd.delisted.mean()), 3),
                     "dl_mean": round(float(dd[dd.delisted][outcome].mean()), 4),
                     "survivor_mean": round(float(dd[~dd.delisted][outcome].mean()), 4)}
    return out
