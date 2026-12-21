"""RT-audit: 30 random B53 dev events with inputs: market cap, TTM gross profit as filed (date of the latest filing
used <= month-end), currency, own-history window (strictly earlier months)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from RT2_common import frame
from pipeline.settings import CACHE
pd.set_option("display.width", 250)
p = pd.read_pickle(CACHE / "history" / "panel_full.pkl")
p = p[p.month <= "2023-12-31"][["symbol", "month", "last_filed", "c_gross_profit", "c_currency", "c_balance_date", "mcap"]]
bf = pd.read_pickle(CACHE / "history" / "tournament" / "B_features.pkl")[["symbol", "month", "l_pgp"]]
d = frame("dev")
e = d[d.B53][["symbol", "month", "mcap", "excess_decline", "oh3_l_pgp"]].sample(30, random_state=3).sort_values(["symbol", "month"])
rows = []
for r in e.itertuples():
    q = p[(p.symbol == r.symbol) & (p.month == r.month)].iloc[0]
    h = bf[(bf.symbol == r.symbol) & (bf.month < r.month) & (bf.month >= r.month - pd.DateOffset(months=36))]
    rows.append({"symbol": r.symbol, "month": r.month.date(), "mcap_bn": round(r.mcap / 1e9, 1), "cur": q.c_currency,
                 "gp_ttm_local_bn": round(float(q.c_gross_profit) / 1e9, 2), "last_filed": q.last_filed,
                 "filed_ok": str(q.last_filed) <= r.month.strftime("%Y-%m-%d"), "bal_date": q.c_balance_date,
                 "P/GP": round(float(np.exp(bf[(bf.symbol == r.symbol) & (bf.month == r.month)].l_pgp.iloc[0])), 1),
                 "own_med_P/GP": round(float(np.exp(h.l_pgp.median())), 1), "hist_months": int(h.l_pgp.notna().sum()),
                 "hist_last": h.month.max().date(), "disc": round(r.oh3_l_pgp, 2), "exdecl": round(r.excess_decline, 2)})
print(pd.DataFrame(rows).to_string(index=False))
