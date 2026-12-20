"""Build the Discover universe from config.toml (D-030, D-034).

Steps: Yahoo screener by industry → exchange-listed only → SEC filer check →
size (peak 12-month and current market cap) and liquidity floors → merge share classes (same SEC CIK).
Writes cache/universe.csv.
"""
import time
from datetime import date, timedelta

import pandas as pd
import yfinance as yf
from yfinance import EquityQuery as Q

from . import sec
from .settings import CACHE, config

ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"}
PERIODIC_FORMS = ANNUAL_FORMS | {"10-Q", "10-Q/A", "6-K", "8-K"}


def screen(industry: str, min_mcap: float) -> list[dict]:
    q = Q("and", [Q("eq", ["region", "us"]), Q("eq", ["industry", industry]), Q("gt", ["intradaymarketcap", min_mcap])])
    rows, offset = [], 0
    while True:
        for attempt in range(5):
            try:
                res = yf.screen(q, offset=offset, size=250, sortField="intradaymarketcap", sortAsc=False)
                break
            except Exception:
                time.sleep(2 ** attempt)
        else:
            raise RuntimeError(f"Yahoo screener failed for {industry}")
        quotes = res.get("quotes", [])
        rows += [{"symbol": x.get("symbol"), "name": x.get("longName") or x.get("shortName"), "industry": industry,
                  "exchange": x.get("fullExchangeName") or x.get("exchange"), "market_cap": x.get("marketCap"),
                  "price": x.get("regularMarketPrice"), "avg_vol_3m": x.get("averageDailyVolume3Month")}
                 for x in quotes]
        offset += len(quotes)
        if not quotes or offset >= res.get("total", 0):
            return rows
        time.sleep(1)


def build() -> pd.DataFrame:
    cfg = config()["universe"]
    rows = []
    for ind in cfg["industries"]:
        rows += screen(ind, cfg["current_market_cap_min_usd"])
        time.sleep(0.5)
    u = pd.DataFrame(rows).drop_duplicates("symbol")
    if cfg["exchange_listed_only"]:
        u = u[~u.exchange.fillna("").str.startswith("OTC")]

    # SEC filer check (D-025): files periodic reports with the SEC (any 10-K/10-Q/20-F/40-F/6-K/8-K in ~18 months).
    # Recent IPOs count as filers before their first annual report; the enough-data gate handles thin data.
    tmap = sec.ticker_map()
    u["cik"] = u.symbol.map(lambda s: tmap.get(s.replace(".", "-"), tmap.get(s, {})).get("cik"))
    cutoff = (date.today() - timedelta(days=550)).isoformat()
    forms, last_annual, last_periodic = {}, {}, {}
    for cik in u.cik.dropna().astype(int).unique():
        sub = sec.submissions(int(cik)) or {}
        rec = sub.get("filings", {}).get("recent", {})
        pairs = list(zip(rec.get("form", []), rec.get("filingDate", [])))
        annual = [(d, f) for f, d in pairs if f in ANNUAL_FORMS]
        periodic = [d for f, d in pairs if f in PERIODIC_FORMS]
        if periodic:
            last_periodic[cik] = max(periodic)
        if annual:
            d, f = max(annual)
            forms[cik], last_annual[cik] = f.replace("/A", ""), d
    u["annual_form"] = u.cik.map(forms)
    u["last_annual_filing"] = u.cik.map(last_annual)
    u["last_periodic_filing"] = u.cik.map(last_periodic)
    u["sec_filer"] = u.last_periodic_filing.fillna("") >= cutoff
    u["annual_form"] = u.annual_form.fillna("none yet")

    # size and liquidity
    px = yf.download(list(u.symbol), period="1y", auto_adjust=False, progress=False, threads=True)["Close"]
    shares = u.market_cap / u.price
    u["peak_market_cap_12m"] = [px[s].max() * sh if s in px else None for s, sh in zip(u.symbol, shares)]
    u["avg_dollar_volume"] = u.avg_vol_3m * u.price
    keep = ((u.peak_market_cap_12m >= cfg["peak_market_cap_min_usd"])
            & (u.market_cap >= cfg["current_market_cap_min_usd"])
            & (u.avg_dollar_volume >= cfg["avg_dollar_volume_min_usd"]) & u.sec_filer)
    keep |= u.symbol.isin(cfg["always_include"])
    keep &= ~u.symbol.isin(cfg["always_exclude"])
    dropped = u[~keep]
    u = u[keep].copy()

    if cfg["merge_share_classes"]:
        u = u.sort_values("avg_dollar_volume", ascending=False).drop_duplicates("cik")
    if not cfg["include_foreign_companies"]:
        u = u[u.annual_form == "10-K"]
    u = u.sort_values("market_cap", ascending=False).reset_index(drop=True)
    u.to_csv(CACHE / "universe.csv", index=False)
    dropped.to_csv(CACHE / "universe_dropped.csv", index=False)
    return u


if __name__ == "__main__":
    u = build()
    print(f"Universe: {len(u)} companies")
    print(u.annual_form.value_counts().to_string())
