"""RT-audit: share-basis breaks in the panel market cap (ADR ratio changes, share-class tag switches).
Implied share count = mcap / split-adjusted price. A month-over-month step > 1.5x or < 0.67x is a basis break
(real buybacks/issuance never move the count that much in a month, except mergers)."""
import numpy as np, pandas as pd
from pipeline.settings import CACHE
p = pd.read_pickle(CACHE / "history" / "panel_full.pkl")
p = p[p.month <= "2023-12-31"].sort_values(["symbol", "month"])
p["sh"] = p.mcap / p.price_split_adj
p["step"] = p.groupby("symbol").sh.transform(lambda s: s / s.ffill().shift())
br = p[(p.step > 1.5) | (p.step < 1 / 1.5)][["symbol", "month", "step", "mcap", "c_currency", "delisted"]]
br.to_pickle("/private/tmp/claude-501/s/807778857753/scratchpad/basis_breaks.pkl")
print("basis breaks:", len(br), "symbols:", br.symbol.nunique())
big = br.merge(p.groupby("symbol").mcap.max().rename("mcap_max"), on="symbol")
print(big[big.mcap_max >= 8e9].assign(mcap_bn=lambda x: (x.mcap / 1e9).round(1)).drop(columns=["mcap", "mcap_max"]).round(2).to_string(index=False))
