"""Point-in-time history for the Phase 3 validation study (METHODOLOGY: "How metric choices are validated").

Survivorship and look-ahead safeguards:
- Universe at each month-end is rebuilt from that date's market cap and liquidity, not today's.
- Candidates = every currently listed US tech company Yahoo knows (down to $20M today, so companies that crashed
  out of today's universe are kept) + companies that stopped trading (pipeline/delisted.py, Tiingo prices, D-052).
- Fundamentals use only SEC figures filed on or before each date (sec.as_of).
"""
import time

import numpy as np
import pandas as pd
import yfinance as yf

from . import sec, universe
from .settings import CACHE, config

H = CACHE / "history"
H.mkdir(exist_ok=True)
START = "2011-01-01"


def listed_candidates(min_mcap: float = 2e7) -> pd.DataFrame:
    """All US-listed tech companies in the agreed Yahoo industries, any size above min_mcap, mapped to SEC CIKs."""
    path = H / "listed_candidates.csv"
    if path.exists():
        return pd.read_csv(path, keep_default_na=False, na_values=[""]).dropna(subset=["symbol", "cik"])
    cfg = config()["universe"]
    rows = []
    for ind in cfg["industries"]:
        rows += universe.screen(ind, min_mcap)
        time.sleep(0.5)
    d = pd.DataFrame(rows).drop_duplicates("symbol")
    d = d[~d.exchange.fillna("").str.contains("OTC|Other OTC|Pink", case=False)]
    tm = sec.ticker_map()
    d["cik"] = d.symbol.map(lambda s: (tm.get(s.replace("-", ".").upper()) or tm.get(s.upper()) or {}).get("cik"))
    d = d.dropna(subset=["cik"])
    d["cik"] = d.cik.astype(int)
    d.to_csv(path, index=False)
    return d


def download_prices(symbols: list[str]) -> pd.DataFrame:
    """Daily split-adjusted close, dividend-adjusted close, volume and split events since 2011 (Yahoo)."""
    path = H / "yahoo_prices.pkl"
    if path.exists():
        return pd.read_pickle(path)
    frames = []
    for i in range(0, len(symbols), 100):
        chunk = symbols[i:i + 100]
        for attempt in range(4):
            try:
                frames.append(yf.download(chunk, start=START, auto_adjust=False, actions=True, progress=False,
                                          threads=True, group_by="column"))
                break
            except Exception:
                time.sleep(2 ** attempt)
        time.sleep(1)
    px = pd.concat(frames, axis=1)
    px.to_pickle(path)
    return px


def shares_history(facts: dict) -> pd.Series:
    """Shares outstanding over time, as reported (cover-page count, else weighted basic), indexed by filing date.

    Filing date, not period end, so the value is only 'known' once filed (no look-ahead).
    """
    vals = []
    for ns, tag in [("dei", "EntityCommonStockSharesOutstanding")]:
        node = facts.get("facts", {}).get(ns, {}).get(tag)
        if node:
            by_filed = {}
            for unit_vals in node["units"].values():
                for v in unit_vals:  # multi-class companies report one value per class on the same date: sum them
                    by_filed.setdefault((v.get("filed"), v["end"]), []).append(v["val"])
            vals += [(f, sum(x)) for (f, _), x in by_filed.items() if f]
    if not vals:
        for v in sec.series(facts, "basic_shares"):
            if v.get("filed") and v["start"]:
                vals.append((v["filed"], v["val"]))
    if not vals:
        return pd.Series(dtype=float)
    s = pd.Series(dict(vals)).sort_index()
    s.index = pd.to_datetime(s.index)
    return s[~s.index.duplicated(keep="last")]


def market_cap_history(close_splitadj: pd.Series, splits: pd.Series, shares: pd.Series) -> pd.Series:
    """Daily market cap = raw close x shares as reported at the time.

    Yahoo's 'Close' is split-adjusted, so the raw close = adjusted close x (product of later split ratios).
    """
    if close_splitadj.dropna().empty or shares.empty:
        return pd.Series(dtype=float)
    sp = splits[splits > 0].reindex(close_splitadj.index).fillna(1.0)
    later = sp[::-1].cumprod()[::-1].shift(-1).fillna(1.0)   # splits strictly after each date
    raw = close_splitadj * later
    sh = shares.reindex(raw.index.union(shares.index)).sort_index().ffill().reindex(raw.index)
    # guard: share counts tagged in thousands/millions by mistake (see quality.dilution)
    med = sh.median()
    sh = sh.where(~((sh > 0) & (med / sh > 100)), sh * 1e3)
    return raw * sh
