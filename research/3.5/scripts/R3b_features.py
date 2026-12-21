"""R3b (rerun of T2 on the full panel incl. delisted .DL names): derive extra price/volume measures from daily prices (Yahoo survivors + Tiingo delisted), point-in-time at each panel row's date.

Only daily data up to 2023-12-31 is read (hold-out months are never touched). Output: cache/history/r3b_features.pkl
(cache/ is git-ignored). Each feature at date d uses prices on or before d only.
"""
import numpy as np
import pandas as pd

from pipeline import evaluate as e

CUT = pd.Timestamp("2023-12-31")
from pipeline.delisted_panel import daily_prices
y = daily_prices()
y = y[y.index <= CUT]
adj = y["Adj Close"]
vol = y["Volume"]
spy = adj["SPY"].ffill() if "SPY" in adj else None

r = adj.pct_change(fill_method=None)
ma21, ma50, ma200 = adj.rolling(21).mean(), adj.rolling(50).mean(), adj.rolling(200).mean()
lo21 = adj.rolling(21, min_periods=21).min()
new1m = (adj <= lo21) & adj.notna()                       # close is the lowest of its trailing 21 trading days
lo252 = adj.rolling(252, min_periods=200).min()
new12m = (adj <= lo252) & adj.notna()
v21 = r.rolling(21).std() * np.sqrt(252)
v63 = r.rolling(63).std() * np.sqrt(252)
v252 = r.rolling(252).std() * np.sqrt(252)
upv = (vol.where(r > 0, 0)).rolling(50).sum()
dnv = (vol.where(r < 0, 0)).rolling(50).sum()
feat = {
    "mom_12_1": adj.shift(21) / adj.shift(252) - 1,
    "mom_6_1": adj.shift(21) / adj.shift(126) - 1,
    "ret_3m": adj / adj.shift(63) - 1,
    "ret_36m": adj / adj.shift(756) - 1,
    "ret_36_12": adj.shift(252) / adj.shift(756) - 1,
    "ma21_vs_ma200": ma21 / ma200 - 1,
    "ma50_slope_21d": ma50 / ma50.shift(21) - 1,
    "price_vs_ma50": adj / ma50 - 1,
    "new_1m_low_10d": new1m.rolling(10).max(),
    "new_12m_low_10d": new12m.rolling(10).max(),
    "days_since_low_3m": adj.rolling(63, min_periods=63).apply(lambda a: len(a) - 1 - np.nanargmin(a), raw=True),
    "above_low_3m": adj / adj.rolling(63, min_periods=63).min() - 1,
    "vol_3m": v63,
    "vol_3m_vs_1y": v63 / v252,
    "vol_1m_vs_peak6m": v21 / v21.rolling(126, min_periods=100).max(),
    "updown_vol_50d": np.log(upv / dnv.replace(0, np.nan)),
}

p = pd.read_pickle(e.H / "panel_full.pkl")
p = p[p.month <= CUT][["symbol", "month", "date"]]
out = []
for name, f in feat.items():
    s = f.stack(future_stack=True).rename(name)
    s.index.names = ["date", "symbol"]
    out.append(s)
F = pd.concat(out, axis=1).reset_index()
F = p.merge(F, on=["date", "symbol"], how="left")
F["new_1m_low_10d"] = F["new_1m_low_10d"].astype(float)
F["new_12m_low_10d"] = F["new_12m_low_10d"].astype(float)
F.to_pickle(e.H / "r3b_features.pkl")
print(F.shape, F.notna().mean().round(3).to_dict())
