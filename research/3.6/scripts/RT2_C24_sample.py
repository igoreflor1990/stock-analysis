"""RT-audit: 30 random C24 events (dev+val), with the trades that make them, to check timing and content."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from RT2_common import frame
from pipeline.settings import CACHE
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 28)
p = pd.read_pickle(CACHE / "history" / "tournament" / "RT2_trades.pkl")
c = pd.read_pickle(CACHE / "history" / "tournament" / "C_trades.pkl")
E = pd.concat([frame(x).query("C24") for x in ["dev", "val"]])
S = E.sample(30, random_state=11).sort_values(["symbol", "month"])
viol = 0
for r in S.itertuples():
    w = c[(c.cik == r.cik) & c.od & (c.filed <= r.month) & (c.date > r.month - pd.Timedelta(days=182))]
    b = w[(w.TRANS_CODE == "P") & ~w.routine & (w.value >= 25e3)]
    late = c[(c.cik == r.cik) & c.od & (c.filed > r.month) & (c.date <= r.month) & (c.date > r.month - pd.Timedelta(days=182))]
    viol += int((b.filed > r.month).sum())
    print(f"{r.symbol:8s} {r.month.date()} mcap ${r.mcap/1e9:.1f}B exdecl {r.excess_decline:+.2f} | bought ${b.value.sum()/1e3:,.0f}k "
          f"({b.RPTOWNERCIK.nunique()} buyers) sold ${w[w.TRANS_CODE=='S'].value.sum()/1e3:,.0f}k | trades filed after month-end "
          f"(correctly ignored): {len(late)}")
    for t in b.itertuples():
        print(f"      P {t.RPTOWNERNAME[:26]:26s} {str(t.RPTOWNER_TITLE)[:18]:18s} off={t.officer} dir={t.director} "
              f"trade {t.date.date()} filed {t.filed.date()} {t.shares:,.0f} x ${t.px:.2f} = ${t.value/1e3:,.0f}k")
print("contributing trades filed after the month-end:", viol)
