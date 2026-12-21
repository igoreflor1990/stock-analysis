"""Monthly point-in-time panel, 2012–2026, for the validation study (step 3.5, D-051).

One row per company per month-end: price-based measures, fundamentals as filed by that date, eligibility under that
date's size and liquidity, and forward returns. Forward returns are the only future information, kept in fwd_* columns.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import yfinance as yf

from . import cheap, history, intact, quality, sec
from .settings import CACHE, config

H = CACHE / "history"
MONTHS = pd.date_range("2012-01-31", "2026-11-30", freq="BME")


# ---------- prices ----------

def _weekly_beta(r: pd.Series, m: pd.Series) -> float:
    ok = r.notna() & m.notna()
    if ok.sum() < config()["punished"]["beta_min_weeks"]:
        return np.nan
    b = np.cov(r[ok], m[ok])[0, 1] / np.var(m[ok], ddof=1)
    w = config()["punished"]["beta_raw_weight"]
    return w * b + (1 - w)


def price_block(sym: str, px: pd.DataFrame, spy: pd.Series, shares: pd.Series) -> pd.DataFrame:
    adj = px["Adj Close"][sym].dropna()
    if len(adj) < 260:
        return pd.DataFrame()
    close = px["Close"][sym].reindex(adj.index)
    vol = px["Volume"][sym].reindex(adj.index)
    splits = px["Stock Splits"][sym].reindex(adj.index).fillna(0) if "Stock Splits" in px else pd.Series(0, adj.index)
    mcap = history.market_cap_history(close, splits, shares)
    spy = spy.reindex(adj.index).ffill()
    dv = (close * vol).rolling(63, min_periods=40).mean()
    ma50, ma200 = adj.rolling(50).mean(), adj.rolling(200).mean()
    wk_r, wk_m = adj.resample("W-FRI").last().pct_change(), spy.resample("W-FRI").last().pct_change()
    delta = adj.diff()
    rsi = 100 - 100 / (1 + delta.clip(lower=0).rolling(14).mean() / (-delta.clip(upper=0)).rolling(14).mean())
    rows = []
    for m in MONTHS:
        if m < adj.index[0] + pd.Timedelta(days=365) or m > adj.index[-1]:
            continue
        i = adj.index.searchsorted(m, side="right") - 1
        d = adj.index[i]
        win = adj.iloc[max(0, i - 251): i + 1]
        hi_d = win.idxmax()
        lo_d = win.idxmin()
        ret_hi = adj.iloc[i] / win.max() - 1
        spy_hi = spy.loc[d] / spy.loc[hi_d] - 1
        wr, wm = wk_r.loc[:d].iloc[-104:], wk_m.loc[:d].iloc[-104:]
        beta = _weekly_beta(wr, wm)
        mc = mcap.iloc[:i + 1]
        rows.append({
            "symbol": sym, "month": m, "date": d, "price": adj.iloc[i], "price_split_adj": close.iloc[i],
            "mcap": mc.iloc[-1] if len(mc) else np.nan, "mcap_peak_12m": mc.iloc[-252:].max() if len(mc) else np.nan,
            "dollar_vol_3m": dv.iloc[i], "ret_from_high": ret_hi, "spy_since_high": spy_hi, "beta": beta,
            "excess_decline": ret_hi - (beta if pd.notna(beta) else 1.0) * spy_hi,
            "days_since_high": (d - hi_d).days, "days_since_low": (d - lo_d).days,
            "above_low": adj.iloc[i] / win.min() - 1,
            "ret_12m": adj.iloc[i] / adj.iloc[max(0, i - 252)] - 1, "spy_12m": spy.iloc[i] / spy.iloc[max(0, i - 252)] - 1,
            "ret_1m": adj.iloc[i] / adj.iloc[max(0, i - 21)] - 1,
            "ma50_vs_ma200": ma50.iloc[i] / ma200.iloc[i] - 1, "price_vs_ma200": adj.iloc[i] / ma200.iloc[i] - 1,
            "ma50_slope_20d": ma50.iloc[i] / ma50.iloc[max(0, i - 20)] - 1, "rsi14": rsi.iloc[i],
            "vol_spike": vol.iloc[max(0, i - 20): i + 1].max() / vol.iloc[max(0, i - 252): i + 1].median()
            if vol.iloc[max(0, i - 252): i + 1].median() else np.nan,
        })
        for h, n in [(126, "6m"), (252, "12m"), (504, "24m")]:
            j = i + h
            if j < len(adj):
                rows[-1][f"fwd_{n}"] = adj.iloc[j] / adj.iloc[i] - 1
                rows[-1][f"fwd_{n}_spy"] = spy.iloc[j] / spy.iloc[i] - 1
            elif i + 21 < len(adj):  # stopped trading inside the window: return to last price, flagged
                rows[-1][f"fwd_{n}"] = adj.iloc[-1] / adj.iloc[i] - 1 if adj.index[-1] < pd.Timestamp("2026-12-01") else np.nan
                rows[-1][f"fwd_{n}_spy"] = spy.loc[adj.index[-1]] / spy.iloc[i] - 1 if pd.notna(rows[-1][f"fwd_{n}"]) else np.nan
                rows[-1][f"fwd_{n}_ended"] = True
    return pd.DataFrame(rows)


# ---------- fundamentals as filed ----------

def fundamentals_block(cik: int, splits: dict, first_periodic: str | None) -> pd.DataFrame:
    f = sec.company_facts(cik)
    if not f:
        return pd.DataFrame()
    f = sec.trim(f)
    filed = sorted({v.get("filed") for n in f["facts"].values() for t in n.values() for vals in t["units"].values()
                    for v in vals if v.get("filed")})
    rows, cache_key, last = [], None, None
    for m in MONTHS:
        day = m.strftime("%Y-%m-%d")
        key = max((x for x in filed if x <= day), default=None)
        if key is None:
            continue
        if key != cache_key:
            g = sec.as_of(f, day)
            a = intact.compute(g)
            q = quality.quality(g)
            c = cheap.statement_inputs(g)
            listed = first_periodic if first_periodic and (m - pd.Timestamp(first_periodic)).days < 4 * 365 else None
            dsp = {k: v for k, v in splits.items() if k <= day}
            try:
                dl = quality.dilution(g, dsp, listed, None, m.date())
            except ValueError:
                dl = {}
            last = {**{f"i_{k}": v for k, v in a.items() if not isinstance(v, (list, dict))},
                    **{f"q_{k}": v for k, v in q.items()}, **{f"c_{k}": v for k, v in c.items()},
                    **{f"d_{k}": v for k, v in dl.items()}}
            cache_key = key
        rows.append({"cik": cik, "month": m, "last_filed": key, **last})
    return pd.DataFrame(rows)


def _fund_worker(args):
    cik, splits, fp = args
    try:
        return fundamentals_block(cik, splits, fp)
    except Exception as e:  # keep going; failures are listed in the build log
        return pd.DataFrame([{"cik": cik, "error": f"{type(e).__name__}: {e}"[:200]}])


def build(workers: int = 6) -> pd.DataFrame:
    c = history.listed_candidates()
    px = history.download_prices(sorted(set(c.symbol) | {"SPY", "RSP"}))
    spy = px["Adj Close"]["SPY"].dropna()
    # SEC facts first (paced, sequential), then parallel point-in-time computation
    first = {}
    for cik in c.cik.unique():
        sec.company_facts(int(cik))
        sub = sec.submissions(int(cik)) or {}
        rec = pd.DataFrame(sub.get("filings", {}).get("recent", {}))
        per = rec[rec.form.isin(["10-Q", "10-K", "20-F", "40-F"])] if not rec.empty else rec
        first[int(cik)] = None if sub.get("filings", {}).get("files") or per.empty else per.filingDate.min()
    splits = {}
    for s, cik in c[["symbol", "cik"]].values:
        sp = px["Stock Splits"][s].dropna() if s in px["Stock Splits"] else pd.Series(dtype=float)
        splits[int(cik)] = {str(k.date()): float(v) for k, v in sp[sp > 0].items()}
    with ProcessPoolExecutor(workers) as ex:
        fund = pd.concat(ex.map(_fund_worker, [(int(k), splits.get(int(k), {}), first.get(int(k)))
                                               for k in c.cik.unique()]), ignore_index=True)
    fund.to_pickle(H / "panel_fundamentals.pkl")
    prices = []
    for s, cik in c[["symbol", "cik"]].values:
        sh = history.shares_history(sec.trim(sec.company_facts(int(cik)) or {}))
        b = price_block(s, px, spy, sh)
        if not b.empty:
            b["cik"] = int(cik)
            b["industry"] = c.set_index("symbol").industry.get(s)
            prices.append(b)
    pp = pd.concat(prices, ignore_index=True)
    pp.to_pickle(H / "panel_prices.pkl")
    panel = pp.merge(fund.drop(columns=[x for x in ["error"] if x in fund]), on=["cik", "month"], how="left")
    cs = c.set_index("symbol")
    panel = fix_market_caps(panel, cs.market_cap, cs.price)
    panel.to_pickle(H / "panel.pkl")
    return panel


if __name__ == "__main__":
    p = build()
    print(p.shape)


def fix_market_caps(panel: pd.DataFrame, yahoo_mcap: pd.Series, yahoo_price: pd.Series) -> pd.DataFrame:
    """Rescale market caps whose SEC share count doesn't match the traded line (ADR ratios, share-class tags).

    Factor = Yahoo's implied share count today ÷ the panel's implied share count at its latest month; applied to the
    whole history when outside 0.75–1.33. Assumes the ADR ratio didn't change (stated limit). Companies Yahoo doesn't
    cover (stopped trading) keep SEC-based values.
    """
    last = panel.sort_values("month").groupby("symbol").last()
    panel_shares = last.mcap / last.price_split_adj if "price_split_adj" in last else None
    if panel_shares is None:
        return panel
    y_shares = (yahoo_mcap / yahoo_price).reindex(last.index)
    k = (y_shares / panel_shares).replace([np.inf, -np.inf], np.nan)
    k = k[(k < 0.75) | (k > 1.33)].dropna()
    panel = panel.copy()
    panel["mcap_scaled"] = panel.symbol.isin(k.index)
    for col in ["mcap", "mcap_peak_12m"]:
        panel[col] = panel[col] * panel.symbol.map(k).fillna(1.0)
    return panel
