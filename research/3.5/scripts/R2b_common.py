"""R2b shared code: historical Opportunity Index (as pipeline/score.py would compute it) and portfolio simulation.

Uses only evaluate.load('dev'|'val') via T3_common.prepare (eligible universe, USD yields, EV, industry gaps, EV/GP
residual). Hold-out signal months are never read; daily-price features (t2_features) and SPY prices are cut at 2023-12-31;
insider trades read only up to 2023-12-31.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import T3_common as t3  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402
from pipeline import score  # noqa: E402
from pipeline.settings import CACHE, config  # noqa: E402

CUT = pd.Timestamp("2023-12-31")
SCORED = ["S_intact", "S_cheap", "S_quality", "S_dilution"]  # historically computable components carrying weight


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


def measures(period: str) -> pd.DataFrame:
    """Eligible rows with the measure columns named as config.toml [score] expects."""
    p = t3.prepare(period).copy()
    assert p.month.max() <= CUT
    out = p[["symbol", "month", "cik", "industry", "excess_decline", "x_12m", "x_24m", "i_acquisition_distorted",
             "d_dil_source"]].copy()
    out["excess"] = p.excess_decline
    for a, b in {"d_rev_growth": "i_d_rev_growth", "d_gm": "i_d_gm", "d_om": "i_d_om", "d_oe_m": "i_d_oe_m",
                 "q_break": "i_q_break", "billings_growth_gap": "i_billings_growth_gap",
                 "rpo_growth_gap": "i_rpo_growth_gap", "receivables_gap": "i_receivables_gap",
                 "ebit_yield": "ebit_ev", "fcf_sbc_yield": "fcfsbc_ev", "ebit_yield_relative": "ebit_ev_ind",
                 "fcf_sbc_yield_relative": "fcfsbc_ev_ind", "evgp_resid": "evgp_resid",
                 "gp_to_op_assets": "q_gp_to_op_assets", "gm_stdev": "q_gm_stdev", "dil_3y_pa": "d_dil_3y_pa"}.items():
        out[a] = pd.to_numeric(p[b], errors="coerce")
    out["dil_too_new"] = p.d_dil_source.eq("too new")
    # insider buyers: from signal month 2020-07 (first full 182-day window); 0 when none; NaN (not available) before
    ins_months = sorted(m for m in out.month.unique() if m >= pd.Timestamp("2020-07-01"))
    out["insider_buyers"] = np.nan
    if ins_months:
        b = _insider_buyers(ins_months)
        cik = pd.to_numeric(out.cik, errors="coerce")
        key = pd.MultiIndex.from_arrays([cik, out.month])
        s = b.set_index(["cik", "month"]).insider_buyers
        vals = s.reindex(key).values
        m = (out.month >= pd.Timestamp("2020-07-01")).values
        out.loc[m, "insider_buyers"] = np.nan_to_num(vals[m].astype(float), nan=0.0)
    # 3-month volatility (daily-price feature, cut at 2023-12)
    f = pd.read_pickle(ev.H / "t2_features.pkl")[["symbol", "month", "vol_3m"]]
    f = f[f.month <= CUT]
    out = out.merge(f, on=["symbol", "month"], how="left")
    out["punished"] = out.excess_decline <= config()["punished"]["gate_excess_decline_max"]
    return out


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


def build(period: str, weights: dict | None = None, check_default: bool = False) -> pd.DataFrame:
    d = measures(period)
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
    return d


def spy_drawdown() -> pd.Series:
    """SPY close vs trailing 252-day high, at each month-end, prices cut at 2023-12-31."""
    y = pd.read_pickle(ev.H / "yahoo_prices.pkl")
    s = y[("Adj Close", "SPY")].dropna() if ("Adj Close", "SPY") in y.columns else None
    if s is None:
        raise KeyError("SPY not in yahoo_prices.pkl")
    s = s[s.index <= CUT]
    dd = s / s.rolling(252, min_periods=150).max() - 1
    return dd.resample("BME").last()


def simulate(d: pd.DataFrame, select: pd.Series, n: int, rank_col: str = "index", outcome: str = "x_12m") -> dict:
    """Each month take the top n of the selected rows by rank_col; cohort = mean outcome. Returns stats + series."""
    sel = d[select & d[rank_col].notna()]
    picks = sel.sort_values(rank_col, ascending=False).groupby("month").head(n)
    coh = picks.groupby("month")[outcome].mean()
    cnt = picks.groupby("month").size()
    knife = picks.groupby("month")[outcome].apply(lambda x: (x < -0.30).mean())
    uni = d.groupby("month")[outcome].mean()
    pun = d[d.punished].groupby("month")[outcome].mean()
    sets = picks.groupby("month").symbol.apply(set)
    months = sorted(sets.index)
    turn = [1 - len(sets[b] & sets[a]) / len(sets[b]) for a, b in zip(months[:-1], months[1:]) if len(sets[b])]

    def yt(x):
        y = x.groupby(x.index.year).mean()
        return round(float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), 2) if len(y) > 2 else None

    j = pd.concat([coh, uni.reindex(coh.index), pun.reindex(coh.index)], axis=1, keys=["c", "u", "p"])
    return {
        "months": int(len(coh)), "avg_names": round(float(cnt.mean()), 1), "min_names": int(cnt.min()),
        "mean": round(float(coh.mean()), 4), "median": round(float(coh.median()), 4),
        "share_beat_spy": round(float((coh > 0).mean()), 3), "worst": round(float(coh.min()), 4),
        "worst_month": str(coh.idxmin().date()), "best": round(float(coh.max()), 4),
        "knife_share": round(float(knife.mean()), 3), "turnover": round(float(np.mean(turn)), 3) if turn else None,
        "t_yearly": yt(coh),
        "uni_mean": round(float(j.u.mean()), 4), "pun_mean": round(float(j.p.mean()), 4),
        "vs_uni": round(float((j.c - j.u).mean()), 4), "vs_uni_t": yt(j.c - j.u),
        "share_beat_uni": round(float((j.c > j.u).mean()), 3),
        "vs_pun": round(float((j.c - j.p).mean()), 4), "vs_pun_t": yt(j.c - j.p),
        "share_beat_pun": round(float((j.c > j.p).mean()), 3),
        "median_stock": round(float(picks[outcome].median()), 4),
        "by_year": {int(k): round(float(v), 3) for k, v in coh.groupby(coh.index.year).mean().items()},
    }, coh, picks


def bench(d: pd.DataFrame, outcome: str = "x_12m") -> dict:
    out = {}
    for name, m in {"universe": pd.Series(True, index=d.index), "punished": d.punished, "gated": d.gated}.items():
        s = d[m].groupby("month")[outcome].mean()
        kn = d[m].groupby("month")[outcome].apply(lambda x: (x < -0.30).mean())
        out[name] = {"mean": round(float(s.mean()), 4), "median": round(float(s.median()), 4),
                     "share_beat_spy": round(float((s > 0).mean()), 3), "worst": round(float(s.min()), 4),
                     "knife_share": round(float(kn.mean()), 3), "avg_names": round(float(d[m].groupby("month").size().mean()), 1)}
    return out
