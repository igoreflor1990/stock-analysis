"""Yahoo consensus estimates snapshot (Expectations inputs, D-019).

Fetches, per ticker: EPS trend (now, 7/30/60/90 days ago) for this and next fiscal year, revision counts,
analyst counts, revenue estimates, latest earnings surprise, price, fiscal-year end.
Saves one snapshot per day to cache/estimates/ (raw Yahoo data: kept out of the public repo, D-032).
"""
import json
import time
from datetime import date

import pandas as pd
import yfinance as yf

from .settings import CACHE

SNAP = CACHE / "estimates"
SNAP.mkdir(exist_ok=True)


def fetch_one(sym: str) -> dict:
    tk = yf.Ticker(sym)
    out = {"symbol": sym}

    def grab(name, fn):
        try:
            v = fn()
            if isinstance(v, pd.DataFrame):
                return json.loads(v.to_json(orient="index", date_format="iso"))
            return v
        except Exception as e:
            out.setdefault("errors", []).append(f"{name}:{type(e).__name__}")
            return None

    info = grab("info", lambda: tk.info) or {}
    keep = ["currentPrice", "regularMarketPrice", "marketCap", "enterpriseValue", "forwardEps", "trailingEps",
            "numberOfAnalystOpinions", "lastFiscalYearEnd", "nextFiscalYearEnd", "mostRecentQuarter",
            "financialCurrency", "currency", "sharesOutstanding"]
    out["info"] = {k: info.get(k) for k in keep}
    out["eps_trend"] = grab("eps_trend", lambda: tk.eps_trend)
    out["eps_revisions"] = grab("eps_revisions", lambda: tk.eps_revisions)
    out["earnings_estimate"] = grab("earnings_estimate", lambda: tk.earnings_estimate)
    out["revenue_estimate"] = grab("revenue_estimate", lambda: tk.revenue_estimate)
    out["earnings_history"] = grab("earnings_history", lambda: tk.earnings_history)
    return out


def snapshot(symbols: list[str], pause: float = 0.2) -> dict:
    day = date.today().isoformat()
    path = SNAP / f"{day}.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    for s in symbols:
        if s not in data:
            data[s] = fetch_one(s)
            time.sleep(pause)
    path.write_text(json.dumps(data, default=str))
    return data


if __name__ == "__main__":
    u = pd.read_csv(CACHE / "universe.csv")
    d = snapshot(list(u.symbol))
    print(f"snapshot: {len(d)} tickers")
