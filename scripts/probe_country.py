"""Step 2.2 probe: fetch country of incorporation/HQ for exchange-listed candidates (ADR check).

Reads cache/universe_probe.csv, keeps exchange-listed names (not OTC) above $500M,
fetches Yahoo 'country' per ticker with throttling and retries, writes cache/universe_country.csv.
"""
import time
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
u = pd.read_csv(ROOT / "cache/universe_probe.csv")
u = u[~u["exchange"].str.startswith("OTC") & (u["market_cap"] >= 500e6)]
out_path = ROOT / "cache/universe_country.csv"
done = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=["symbol", "country"])
todo = [s for s in u["symbol"] if s not in set(done["symbol"])]
print(f"{len(u)} exchange-listed candidates >= $500M; {len(todo)} to fetch")

rows = done.to_dict("records")
for i, sym in enumerate(todo, 1):
    country = None
    for attempt in range(4):
        try:
            country = yf.Ticker(sym).info.get("country")
            break
        except Exception as e:
            time.sleep(2 ** attempt)
    rows.append({"symbol": sym, "country": country})
    if i % 50 == 0:
        pd.DataFrame(rows).to_csv(out_path, index=False)
        print(f"  {i}/{len(todo)}")
    time.sleep(0.3)
pd.DataFrame(rows).to_csv(out_path, index=False)
print("done; missing country:", sum(r["country"] is None for r in rows))
