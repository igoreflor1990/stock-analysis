"""R3b (T2 rerun, full panel) shared helpers: panel + T2 features, labels, composite scores. Never reads hold-out months."""
import numpy as np
import pandas as pd

from pipeline import evaluate as e
from pipeline.settings import config

FEAT = None


def feats():
    global FEAT
    if FEAT is None:
        FEAT = pd.read_pickle(e.H / "r3b_features.pkl")
        FEAT = FEAT[FEAT.month <= "2023-12-31"]
        FEAT = FEAT.replace([np.inf, -np.inf], np.nan)
    return FEAT


SETS = {
    "balanced": dict(still_falling_ma50_slope_max=-0.05, recovering_min_above_low=0.10, basing_min_days_since_low=15, basing_ma50_slope_band=0.02, still_falling_new_low_days=10),
    "strict": dict(still_falling_ma50_slope_max=-0.03, recovering_min_above_low=0.15, basing_min_days_since_low=20, basing_ma50_slope_band=0.01, still_falling_new_low_days=10),
    "loose": dict(still_falling_ma50_slope_max=-0.08, recovering_min_above_low=0.07, basing_min_days_since_low=10, basing_ma50_slope_band=0.03, still_falling_new_low_days=10),
}


def label(d: pd.DataFrame, c: dict) -> pd.Series:
    """Rules in config order: Still falling -> Recovering -> Basing -> Mixed (D-040)."""
    s = d.ma50_slope_21d
    sf = (d.new_1m_low_10d == 1) | (s < c["still_falling_ma50_slope_max"])
    rec = (d.price_vs_ma50 > 0) & (s > 0) & (d.above_low_3m >= c["recovering_min_above_low"])
    bas = (d.days_since_low_3m >= c["basing_min_days_since_low"]) & (s.abs() <= c["basing_ma50_slope_band"])
    out = np.select([sf, rec, bas], ["Still falling", "Recovering", "Basing"], "Mixed")
    out = pd.Series(out, index=d.index)
    out[s.isna() | d.new_1m_low_10d.isna()] = np.nan
    return out


def pct_rank(d, col, sign=1):
    return (sign * d[col]).groupby(d.month).rank(pct=True)


def load(period: str) -> pd.DataFrame:
    """Panel rows (all, not only eligible) for the period with T2 features, labels and composites."""
    p = e.load(period)
    p = p.merge(feats().drop(columns=["date"]), on=["symbol", "month"], how="left")
    assert p.month.max() <= pd.Timestamp("2023-12-31")
    # config check: Balanced set equals config
    cfg = config()["stabilization_labels"]
    for k, v in SETS["balanced"].items():
        assert abs(cfg[k] - v) < 1e-12, (k, cfg[k], v)
    for name, c in SETS.items():
        p[f"lab_{name}"] = label(p, c)
    p["knife_a1"] = ((p.new_12m_low_10d == 1) & (p.ma50_slope_21d < -0.05)).astype(float).where(p.ma50_slope_21d.notna())
    p["eligible"] = p.index.isin(e.eligible(p).index)
    # relative strength vs industry (leave-one-out mean of other eligible names, same industry, same month)
    el = p[p.eligible]
    g = el.groupby(["month", "industry"]).ret_3m
    s, n = g.transform("sum"), g.transform("count")
    loo = (s - el.ret_3m) / (n - 1)
    allm = el.groupby("month").ret_3m.transform("mean")
    p["rel_ind_3m"] = np.nan
    p.loc[el.index, "rel_ind_3m"] = el.ret_3m - loo.where(n >= 4, allm)
    p["punished"] = p.eligible & (p.excess_decline <= -0.25)
    # fundamental proxy pieces
    ev = p.mcap + p.c_debt.fillna(0) - p.c_cash.fillna(0)
    p["gp_ev"] = (p.c_gross_profit / ev).where((p.c_currency == "USD") & (ev > 0))
    p["neg_dil"] = -p.d_dil_3y_pa
    p["neg_volpeak"] = -p.vol_1m_vs_peak6m
    return p


def add_scores(d: pd.DataFrame) -> pd.DataFrame:
    """Composite scores ranked within the given test set (month by month)."""
    d = d.copy()
    w = {"ma21_vs_ma200": .30, "ma50_slope_21d": .10, "rel_ind_3m": .30, "neg_volpeak": .30}
    r = sum(pct_rank(d, k) * v for k, v in w.items())
    d["stab_score"] = r / sum(w.values())
    fp = ["i_d_rev_growth", "i_d_om", "q_gp_to_op_assets", "gp_ev", "neg_dil"]
    d["fund_proxy"] = pd.concat([pct_rank(d, k) for k in fp], axis=1).mean(axis=1, skipna=True)
    d["fund_proxy"] = d["fund_proxy"].where(pd.concat([d[k].notna() for k in fp], axis=1).sum(axis=1) >= 3)
    d["depth"] = pct_rank(d, "excess_decline", -1)  # deeper fall = higher
    return d


def tail_by_q(d, sig, out="x_12m", q=5):
    """Left-tail share (<-30%) by quintile (Q5 = high signal), pooled."""
    x = d.dropna(subset=[sig, out])
    b = x.groupby("month")[sig].transform(lambda s: pd.qcut(s.rank(method="first"), q, labels=False) if len(s) >= 15 else np.nan)
    return x.groupby(b)[out].apply(lambda s: round(float((s < -0.30).mean()), 3)).tolist()


def yearly_t(s: pd.Series):
    y = s.groupby(s.index.year).mean()
    t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
    return round(float(s.mean()), 4), (round(float(t), 2) if pd.notna(t) else None), {int(k): round(float(v), 3) for k, v in y.items()}
