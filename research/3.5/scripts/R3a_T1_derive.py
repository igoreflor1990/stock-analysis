"""R3a rerun of T1_derive on the full panel (survivors + .DL companies). Prices: delisted_panel.daily_prices().

T1 (Punished): derive extra trailing price measures for dev+val signal months only.

Prices are truncated at 2023-12-31 right after loading, so nothing from the hold-out period is read into the signals.
Outcomes are never computed here; they come from evaluate.load().

Adds per (symbol, month):
  rel_6m        6-month (126 trading days) return minus SPY over the same dates           [Q2 e]
  ind_since_hi  equal-weight industry return from the stock's 12m-high date to the month end
  xs_ind        ret_from_high - ind_since_hi (excess vs own industry, same window)         [Q2 f]
  beta_raw_chk  raw 104-week beta recomputed from weekly returns (check of the Blume back-out)
  vol_1y        annualised std of daily returns over the last 252 trading days            [Q6 c]
Saved to the scratchpad (not the project), path printed at the end.
"""
import sys

import numpy as np
import pandas as pd

import R3a_common  # noqa: F401  (patches ev.load: full panel, exit penalty switch)
from pipeline import evaluate as ev
from pipeline.delisted_panel import daily_prices

OUT = sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t1_derived.pkl"
CUT = pd.Timestamp("2023-12-31")

p = ev.load("dev+val")
assert p.month.max() <= CUT
px = daily_prices()
adj_all = px["Adj Close"]
adj_all = adj_all[adj_all.index <= CUT]          # hold-out prices never enter
del px
spy = adj_all["SPY"].dropna()

# ---- point-in-time equal-weight industry index (members = eligible at the latest month-end) ----
el = ev.eligible(p)[["symbol", "month", "industry"]]
rets = adj_all.pct_change(fill_method=None).clip(-0.5, 1.0)  # guard against bad ticks
months = sorted(el.month.unique())
ind_idx = {}
for ind, g in el.groupby("industry"):
    mem = g.groupby("month").symbol.apply(set).to_dict()
    daily = pd.Series(np.nan, index=rets.index)
    for k, day_block in enumerate(np.split(np.arange(len(rets)), np.searchsorted(rets.index, months, side="right"))):
        if len(day_block) == 0:
            continue
        # block before months[0] uses months[0] membership (only affects 2011 days; noted as minor look-ahead)
        m = months[max(0, k - 1)] if k > 0 else months[0]
        syms = [s for s in mem.get(m, set()) if s in rets.columns]
        if not syms:
            continue
        daily.iloc[day_block] = rets.iloc[day_block][syms].mean(axis=1, skipna=True).values
    ind_idx[ind] = (1 + daily.fillna(0)).cumprod()

rows = []
for sym, g in p.groupby("symbol"):
    if sym not in adj_all:
        continue
    adj = adj_all[sym].dropna()
    s = spy.reindex(adj.index).ffill()
    wk_r, wk_m = adj.resample("W-FRI").last().pct_change(), s.resample("W-FRI").last().pct_change()
    dr = adj.pct_change()
    for _, r in g.iterrows():
        i = adj.index.searchsorted(r.month, side="right") - 1
        if i < 0:
            continue
        d = adj.index[i]
        j = max(0, i - 126)
        rel6 = adj.iloc[i] / adj.iloc[j] - 1 - (s.iloc[i] / s.iloc[j] - 1)
        hi_d = d - pd.Timedelta(days=int(r.days_since_high)) if pd.notna(r.days_since_high) else d
        ind = ind_idx.get(r.industry)
        ind_hi = np.nan
        if ind is not None:
            a = ind.loc[:d].iloc[-1]
            b = ind.loc[:hi_d].iloc[-1] if (ind.index <= hi_d).any() else np.nan
            ind_hi = a / b - 1
        wr, wm = wk_r.loc[:d].iloc[-104:], wk_m.loc[:d].iloc[-104:]
        ok = wr.notna() & wm.notna()
        braw = np.cov(wr[ok], wm[ok])[0, 1] / np.var(wm[ok], ddof=1) if ok.sum() >= 52 else np.nan
        vol = dr.iloc[max(1, i - 251): i + 1].std() * np.sqrt(252)
        rows.append({"symbol": sym, "month": r.month, "rel_6m": rel6, "ind_since_hi": ind_hi,
                     "xs_ind": r.ret_from_high - ind_hi, "beta_raw_chk": braw, "vol_1y": vol})

out = pd.DataFrame(rows)
out.to_pickle(OUT)
print(out.describe().round(3).to_string())
print("saved", OUT, len(out))
