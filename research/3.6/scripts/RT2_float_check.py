"""RT-audit: independent market-cap check. Panel market cap vs the company's own SEC cover-page public float
(dei:EntityPublicFloat, non-affiliate equity value at the float date). Ratio mcap/float is normally 1.0-1.6;
> 2.2 means the panel cap is probably inflated (ADR ratio / share-class error), < 0.6 deflated."""
import gzip, json
import numpy as np, pandas as pd
from pipeline.settings import CACHE

p = pd.read_pickle(CACHE / "history" / "panel_full.pkl")
p = p[p.month <= "2023-12-31"][["symbol", "cik", "month", "mcap", "price_split_adj", "delisted"]]
rows = []
for cik, g in p.groupby("cik"):
    f = CACHE / "sec" / f"facts_{int(cik)}.gz"
    if not f.exists():
        continue
    j = json.loads(gzip.decompress(f.read_bytes()))
    node = j.get("facts", {}).get("dei", {}).get("EntityPublicFloat")
    if not node:
        continue
    fl = {}
    for u, vals in node["units"].items():
        for v in vals:
            if u == "USD":
                fl[v["end"]] = v["val"]
    for sym, gs in g.groupby("symbol"):
        gs = gs.set_index("month").mcap.dropna()
        for e, val in fl.items():
            m = pd.Timestamp(e) + pd.offsets.BMonthEnd(0)
            if m in gs.index and val > 0:
                rows.append({"symbol": sym, "cik": int(cik), "float_date": e, "float_bn": val / 1e9,
                             "mcap_bn": gs[m] / 1e9, "ratio": gs[m] / val})
R = pd.DataFrame(rows)
R.to_pickle("/private/tmp/claude-501/s/807778857753/scratchpad/float_check.pkl")
s = R.groupby("symbol").ratio.median()
print("symbols with float data:", s.size, " median ratio:", round(s.median(), 2))
print("share with ratio > 2.2:", round((s > 2.2).mean(), 3), " < 0.6:", round((s < 0.6).mean(), 3))
print(R[R.symbol.isin(s[(s > 2.2) | (s < 0.6)].index)].groupby("symbol").agg(n=("ratio", "size"), ratio=("ratio", "median"),
      mcap_bn=("mcap_bn", "median"), float_bn=("float_bn", "median")).sort_values("mcap_bn", ascending=False).to_string())
