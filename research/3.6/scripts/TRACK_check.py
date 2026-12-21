"""Accuracy check for pipeline/tracking.py: the live builder vs the history panel for the same month (2026-11-30).
Differences can only come from data refreshed since the history build (prices re-adjusted for dividends, today's
candidate list) — the code path is the same. Prints field agreement and rule-set overlaps."""
import json, shutil
import numpy as np, pandas as pd
from pipeline import evaluate as ev, tracking as tr
from pipeline.settings import CACHE

M = pd.Timestamp("2026-11-30")
live = pd.read_pickle(CACHE / "live/2026-11-30/panel.pkl")
hist = pd.read_pickle(CACHE / "history/panel_full.pkl")
L, H = ev.eligible(live[live.month == M]).set_index("symbol"), ev.eligible(hist[hist.month == M]).set_index("symbol")
print("eligible: live", len(L), "history", len(H), "both", len(L.index.intersection(H.index)))
print(" only live:", sorted(set(L.index) - set(H.index))[:25]); print(" only history:", sorted(set(H.index) - set(L.index))[:25])
both = L.index.intersection(H.index)
for c in ["mcap", "excess_decline", "beta", "d_dil_1y", "i_d_gm", "q_gp_to_op_assets", "dollar_vol_3m"]:
    a, b = pd.to_numeric(L.loc[both, c], errors="coerce"), pd.to_numeric(H.loc[both, c], errors="coerce")
    ok = a.notna() & b.notna()
    rel = ((a - b).abs() / b.abs().clip(lower=1e-9))[ok]
    print(f" {c:20s} n={ok.sum():4d} exact(<0.1%)={float((rel<0.001).mean()):.3f} within1%={float((rel<0.01).mean()):.3f} "
          f"na_mismatch={int((a.isna()!=b.isna()).sum())}  worst={rel.sort_values().tail(3).round(3).to_dict()}")
co = json.loads((tr.OUT / "cohorts/2026-11-30.json").read_text())
gate = -0.25
Hl = H[(H.mcap >= 1e10)]; Hp = Hl[Hl.excess_decline <= gate]
hd = pd.to_numeric(Hp.d_dil_1y, errors="coerce")
hist_sets = {"punished_large": set(Hp.index), "shrinking_shares": set(Hp.index[hd < 0])}
for k, s in hist_sets.items():
    l = set(co["rules"][k])
    print(f"{k}: live {len(l)} history {len(s)} both {len(l & s)} | only live {sorted(l - s)} | only history {sorted(s - l)}")
print("discover_top10 (live):", co["rules"]["discover_top10"])
print("earnings_dip (live):", co["rules"]["earnings_dip"])
print("insider_buying (live):", co["rules"]["insider_buying"])
print("coverage:", co["coverage"])
