"""RT-stats (red team 1) shared code: harness frame + the teams' saved features, candidate masks, fast statistics.

All inputs are point-in-time as built by the teams (A_sue: EPS from the first filing that reported the quarter,
visible only if filed by the month-end; C_features: Form 4 trades counted from filing date; B_features: SEC TTM as
filed; vol_3m: 63-day stdev of daily returns x sqrt(252) at the row's date, from r3b_features.pkl).
"""
import numpy as np
import pandas as pd

from pipeline import harness as hz
from pipeline.settings import CACHE

T = CACHE / "history" / "tournament"
AGENT = "RT-stats"
CYCLICAL = {"Semiconductors", "Semiconductor Equipment & Materials", "Computer Hardware", "Communication Equipment",
            "Consumer Electronics"}
_cache = {}


def load(period="dev"):
    if period in _cache:
        return _cache[period]
    d = hz.frame(period)
    idx = d.index
    a = pd.read_pickle(T / "A_sue.pkl")[["symbol", "month", "eps_yoy", "sue_eps", "rev_yoy"]]
    d = d.merge(a, on=["symbol", "month"], how="left").set_axis(idx)
    c = pd.read_pickle(T / "C_features.pkl")[["cik", "month", "nb91", "usd91", "usd_s91", "nb182", "usd182", "usd_s182",
                                               "nb365", "usd365", "usd_s365"]]
    d["cik"] = d.cik.astype(int)
    d = d.merge(c, on=["cik", "month"], how="left").set_axis(idx)
    for col in c.columns[2:]:
        d[col] = d[col].fillna(0)
    b = pd.read_pickle(T / "B_features.pkl")
    d["oh3_l_pgp"] = b.loc[idx, "oh3_l_pgp"].values
    v = pd.read_pickle(CACHE / "history" / "r3b_features.pkl")[["symbol", "month", "vol_3m"]]
    d = d.merge(v, on=["symbol", "month"], how="left").set_axis(idx)
    d["P"] = d.excess_decline <= -0.25
    d["L"] = d.mcap >= 1e10
    d["lowdil"] = d.d_dil_1y <= 0.02
    d["acq"] = d.i_acquisition_distorted.fillna(False).astype(bool)
    pv = d.vol_3m.where(d.P & d.L)
    d["vol_rank_pl"] = pv.groupby(d.month).rank(pct=True)      # within that month's punished >= $10B names
    d["cyc"] = d.industry.isin(CYCLICAL)
    d["netbuy182"] = (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
    _cache[period] = d
    return d


def masks(d):
    P, L, dil = d.P, d.L, d.d_dil_1y
    base = P & L & (dil <= 0.02)
    return {
        "BASE": base,
        "BASE_f": base & ~(d.vol_rank_pl > 0.8) & ~d.acq,
        "A42": base & (d.eps_yoy < 0),
        "A53": P & L & (d.sue_eps < 0) & (dil <= 0.02),
        "A49": P & L & (d.eps_yoy < 0) & (dil <= 0.05),
        "C24": P & d.netbuy182,
        "C25": P & L & d.netbuy182,
        "B53": P & L & (d.oh3_l_pgp <= -0.40),
        "B39": L & (d.oh3_l_pgp <= -0.40),
    }


def first_months(d, m, gap=1):
    """First month of each flag episode (episode = run of flagged months with no gap > `gap` months)."""
    s = d.loc[m.reindex(d.index).fillna(False).astype(bool), ["symbol", "month"]].sort_values(["symbol", "month"])
    mi = s.month.dt.year * 12 + s.month.dt.month
    new = (s.symbol != s.symbol.shift()) | (mi - mi.shift() > gap)
    out = pd.Series(False, index=d.index)
    out[s.index[new.values]] = True
    return out


def episodes(d, m, gap=1):
    """Episode id per flagged row (NaN otherwise)."""
    s = d.loc[m.reindex(d.index).fillna(False).astype(bool), ["symbol", "month"]].sort_values(["symbol", "month"])
    mi = s.month.dt.year * 12 + s.month.dt.month
    new = (s.symbol != s.symbol.shift()) | (mi - mi.shift() > gap)
    return pd.Series(new.cumsum().values, index=s.index).reindex(d.index)


def yearly_t(coh: pd.Series):
    y = coh.groupby(coh.index.year).mean()
    if len(y) < 3 or y.std(ddof=1) == 0:
        return np.nan, y
    return float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), y


class Fast:
    """Vectorised excess / yearly t / precision for many fixed row sets under many outcome vectors."""

    def __init__(self, d, rowsets: dict):
        self.mcode, months = pd.factorize(d.month, sort=True)
        self.ycode_of_m = pd.DatetimeIndex(months).year.values - pd.DatetimeIndex(months).year.values.min()
        self.nm, self.ny = len(months), self.ycode_of_m.max() + 1
        self.sets = {k: np.asarray(v) for k, v in rowsets.items()}

    def stats(self, y, key):
        r = self.sets[key]
        yy = y[r]
        ok = ~np.isnan(yy)
        r, yy = r[ok], yy[ok]
        if len(r) == 0:
            return np.nan, np.nan, np.nan, np.nan
        mc = self.mcode[r]
        cnt = np.bincount(mc, minlength=self.nm)
        sm = np.bincount(mc, weights=yy, minlength=self.nm)
        has = cnt > 0
        coh = sm[has] / cnt[has]
        yc = self.ycode_of_m[has]
        yc_cnt = np.bincount(yc, minlength=self.ny)
        ym = np.bincount(yc, weights=coh, minlength=self.ny)
        hv = yc_cnt > 0
        yv = ym[hv] / yc_cnt[hv]
        t = np.nan
        if len(yv) >= 3:
            sd = yv.std(ddof=1)
            if sd > 0:
                t = yv.mean() / (sd / np.sqrt(len(yv)))
        return coh.mean(), t, (yy > 0).mean(), (yv > 0).mean()


def shuffle_outcome(d, y, rng, within=None):
    """Company-label permutation preserving run structure: every company gets a random key u (fixed across months);
    inside each (month, size) cell (optionally restricted to rows where `within` is True) companies are ordered by u
    and each takes the outcome of the next company in that order. Because u is fixed, a company's consecutive months
    mostly map to the same donor company, so flag episodes keep their overlapping-outcome structure."""
    sym_code, syms = pd.factorize(d.symbol)
    u = rng.random(len(syms))[sym_code]
    cell, _ = pd.factorize(pd.Series(list(zip(d.month, d["size"].astype(str)))))
    cell = cell.astype(np.int64)
    out = y.copy()
    if within is not None:
        w = np.asarray(within)
        cell = np.where(w, cell, -1)
    order = np.lexsort((u, cell))
    cs = cell[order]
    start = np.r_[True, cs[1:] != cs[:-1]]
    gid = np.cumsum(start) - 1
    gstart = np.flatnonzero(start)
    gend = np.r_[gstart[1:], len(order)]
    pos = np.arange(len(order))
    nxt = pos + 1
    last = nxt == gend[gid]
    nxt[last] = gstart[gid[last]]
    donor = order[nxt]
    valid = cs != -1
    out[order[valid]] = y[donor[valid]]
    return out
