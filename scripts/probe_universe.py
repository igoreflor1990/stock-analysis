"""Step 2.2 probe: gather candidate US tech stocks from free sources and save raw results.

Sources:
  1. Nasdaq Trader symbol directory (every US-listed security, with ETF/test-issue flags).
  2. Yahoo Finance screener via yfinance (industry label, market cap, volume, price).

Output: cache/universe_probe.csv  (raw, re-fetchable, not committed)
Exploration only: the production universe builder comes after the decisions in step 2.2.
"""
import io
import time
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf
from yfinance import EquityQuery as Q

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
CACHE.mkdir(exist_ok=True)

NASDAQ_FILES = {
    "nasdaq": "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
    "other": "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt",
}

# Candidate industries (Yahoo labels). Which ones count as "tech" is the user's decision.
CANDIDATE_INDUSTRIES = {
    "Technology": [
        "Software—Application", "Software—Infrastructure", "Semiconductors",
        "Semiconductor Equipment & Materials", "Information Technology Services",
        "Communication Equipment", "Computer Hardware", "Consumer Electronics",
        "Electronic Components", "Scientific & Technical Instruments",
        "Electronics & Computer Distribution", "Solar",
    ],
    "Communication Services": [
        "Internet Content & Information", "Electronic Gaming & Multimedia", "Entertainment",
    ],
    "Consumer Cyclical": ["Internet Retail"],
}
MIN_MCAP = 300e6  # wide net for exploration; real floor decided with the user


def nasdaq_directory() -> pd.DataFrame:
    frames = []
    for name, url in NASDAQ_FILES.items():
        r = requests.get(url, timeout=30, headers={"User-Agent": "stock-analysis-research-script"})
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text), sep="|")
        df = df[~df.iloc[:, 0].astype(str).str.startswith("File Creation Time")]
        sym_col = "Symbol" if "Symbol" in df.columns else "ACT Symbol"
        df = df.rename(columns={sym_col: "symbol"})
        df["listing_file"] = name
        frames.append(df)
    d = pd.concat(frames, ignore_index=True)
    d.to_csv(CACHE / "nasdaq_directory.csv", index=False)
    return d


def screen_industry(sector: str, industry: str) -> list[dict]:
    q = Q("and", [
        Q("eq", ["region", "us"]),
        Q("eq", ["industry", industry]),
        Q("gt", ["intradaymarketcap", MIN_MCAP]),
    ])
    rows, offset = [], 0
    while True:
        for attempt in range(4):
            try:
                res = yf.screen(q, offset=offset, size=250, sortField="intradaymarketcap", sortAsc=False)
                break
            except Exception as e:  # retry with exponential backoff
                wait = 2 ** attempt
                print(f"  retry {industry} offset {offset} in {wait}s: {e}")
                time.sleep(wait)
        else:
            raise RuntimeError(f"screener failed for {industry}")
        quotes = res.get("quotes", [])
        for x in quotes:
            rows.append({
                "symbol": x.get("symbol"),
                "name": x.get("longName") or x.get("shortName"),
                "sector": sector,
                "industry": industry,
                "exchange": x.get("fullExchangeName") or x.get("exchange"),
                "quote_type": x.get("quoteType"),
                "market_cap": x.get("marketCap"),
                "price": x.get("regularMarketPrice"),
                "avg_vol_3m": x.get("averageDailyVolume3Month"),
                "currency": x.get("currency"),
            })
        total = res.get("total", len(quotes))
        offset += len(quotes)
        if not quotes or offset >= total:
            break
        time.sleep(1)
    return rows


def main():
    d = nasdaq_directory()
    print(f"Nasdaq directory: {len(d)} listed securities "
          f"(ETFs: {(d.get('ETF') == 'Y').sum()}, test issues: {(d.get('Test Issue') == 'Y').sum()})")
    all_rows = []
    for sector, inds in CANDIDATE_INDUSTRIES.items():
        for ind in inds:
            rows = screen_industry(sector, ind)
            print(f"  {sector} / {ind}: {len(rows)}")
            all_rows += rows
            time.sleep(1)
    u = pd.DataFrame(all_rows).drop_duplicates("symbol")
    u["avg_dollar_vol_m"] = u["avg_vol_3m"] * u["price"] / 1e6
    u["in_nasdaq_dir"] = u["symbol"].isin(set(d["symbol"].astype(str)))
    u.to_csv(CACHE / "universe_probe.csv", index=False)
    print(f"Saved {len(u)} candidates to cache/universe_probe.csv")


if __name__ == "__main__":
    main()
