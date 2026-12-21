"""RT-audit: delisted_panel.clean_mcap uses a CENTRED 7-month median (3 future months) and the company's
full-history median share count, i.e. future data decide whether a month's market cap is kept. Which removed
rows would have been candidate events?"""
import numpy as np, pandas as pd
from pipeline.settings import CACHE
H = CACHE / "history"; T = H / "tournament"
full = pd.read_pickle(H / "panel_full.pkl")
full = full[(full.month >= "2012-01-01") & (full.month <= "2023-12-31")]
raw = pd.concat([pd.read_pickle(H / "panel.pkl"), pd.read_pickle(H / "panel_delisted.pkl")])[["symbol", "month", "mcap"]]
full = full.merge(raw.rename(columns={"mcap": "mcap_raw"}), on=["symbol", "month"], how="left")
rm = full[full.mcap_spike_removed.fillna(False)]
print("rows with market cap removed 2012-2023:", len(rm), "symbols:", rm.symbol.nunique())
# would the row have been eligible with the raw cap (and 12m peak) ?
cand = rm[(rm.mcap_raw >= 1e9) & (rm.dollar_vol_3m >= 1e7)]
a = pd.read_pickle(T / "A_sue.pkl"); c = pd.read_pickle(T / "C_features.pkl")
cand = cand.merge(a[["symbol", "month", "eps_yoy"]], on=["symbol", "month"], how="left").merge(
    c[["cik", "month", "nb182", "usd182", "usd_s182"]], on=["cik", "month"], how="left")
P = cand.excess_decline <= -0.25
L = cand.mcap_raw >= 1e10
cand["A42"] = P & L & (cand.eps_yoy < 0) & (cand.d_dil_1y <= 0.02)
cand["C24"] = P & (cand.nb182 >= 1) & (cand.usd182 > cand.usd_s182)
cand["B53_gate"] = P & L
pd.set_option("display.width", 200)
print("removed rows that would pass eligibility with raw cap:", len(cand))
print(cand[cand.A42 | cand.C24 | cand.B53_gate][["symbol", "month", "mcap_raw", "excess_decline", "A42", "C24", "B53_gate"]].to_string(index=False))
