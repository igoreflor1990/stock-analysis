"""RT-audit: panel price fields at the signal month-end for every candidate event: the 'date' is the last trading day
on or before the month-end, the price equals that day's adjusted close, and excess_decline recomputes from daily data
using only the 252 trading days up to that date."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from RT2_common import frame
from pipeline import delisted_panel as dp
px = dp.daily_prices()
adj, spy = px["Adj Close"], px["Adj Close"]["SPY"].dropna()
E = pd.concat([frame(x) for x in ["dev", "val"]])
E = E[E.A42 | E.C24 | E.B53]
bad = []
for r in E.itertuples():
    s = adj[r.symbol].dropna()
    i = s.index.searchsorted(r.month, side="right") - 1
    d = s.index[i]
    ok_date = (d == r.date) and d <= r.month
    ok_px = np.isclose(s.iloc[i], r.price, rtol=1e-6)
    win = s.iloc[max(0, i - 251): i + 1]
    ret_hi = s.iloc[i] / win.max() - 1
    spy_hi = spy.loc[d] / spy.loc[win.idxmax()] - 1
    ex = ret_hi - (r.beta if pd.notna(r.beta) else 1.0) * spy_hi
    if not (ok_date and ok_px and np.isclose(ex, r.excess_decline, atol=1e-6)):
        bad.append((r.symbol, r.month.date(), d.date(), r.date.date(), s.iloc[i], r.price, ex, r.excess_decline))
print("candidate events checked:", len(E), " mismatches:", len(bad))
for b in bad[:20]:
    print("  ", b)
