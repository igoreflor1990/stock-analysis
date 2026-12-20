"""Punished measure (D-015 to D-017): excess decline since the 12-month high, beta-adjusted vs the S&P 500.

excess = stock return from its highest close in the last 12 months to today
         − beta × S&P 500 (SPY) return over the same dates
beta: 2 years of weekly returns vs SPY, pulled toward 1.0 (Blume: 2/3 raw + 1/3 × 1.0; final formula at 3.1).
Prices are total-return (dividend-adjusted).
"""
import numpy as np
import pandas as pd
import yfinance as yf

BLUME_RAW_WEIGHT = 2 / 3  # provisional (step 3.1)


def load_prices(symbols: list[str], period: str = "3y") -> pd.DataFrame:
    px = yf.download(symbols + ["SPY"], period=period, auto_adjust=True, progress=False, threads=True)["Close"]
    return px


def beta(stock: pd.Series, market: pd.Series, weeks: int = 104) -> tuple[float | None, float | None]:
    w = pd.concat([stock, market], axis=1).dropna().resample("W-FRI").last().pct_change().dropna().tail(weeks)
    if len(w) < 52:  # under a year of weekly data: no reliable beta
        return None, None
    raw = np.cov(w.iloc[:, 0], w.iloc[:, 1])[0, 1] / np.var(w.iloc[:, 1], ddof=1)
    return raw, BLUME_RAW_WEIGHT * raw + (1 - BLUME_RAW_WEIGHT)


def measure(px: pd.DataFrame, symbols: list[str]) -> pd.DataFrame:
    spy = px["SPY"].dropna()
    rows = []
    for s in symbols:
        c = px[s].dropna() if s in px else pd.Series(dtype=float)
        if len(c) < 20:
            continue
        last = c.index[-1]
        window = c[c.index > last - pd.DateOffset(years=1)]
        peak_date = window.idxmax()
        stock_ret = c.iloc[-1] / window.max() - 1
        mkt_ret = spy.asof(last) / spy.asof(peak_date) - 1
        raw_b, adj_b = beta(c, spy)
        b = adj_b if adj_b is not None else 1.0
        rows.append({
            "symbol": s, "peak_date": peak_date.date(), "days_since_peak": (last - peak_date).days,
            "drawdown": stock_ret, "market_return": mkt_ret, "beta_raw": raw_b, "beta": b,
            "beta_note": "" if adj_b is not None else "short history: beta set to 1.0",
            "excess": stock_ret - b * mkt_ret, "excess_unadjusted": stock_ret - mkt_ret,
            "short_history": len(c[c.index > last - pd.DateOffset(years=1)]) < 240,
        })
    return pd.DataFrame(rows)
