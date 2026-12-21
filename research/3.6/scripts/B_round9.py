"""Team B round 9: reverse-DCF gap on punished large caps; B53 on USD reporters (post hoc check), dev only."""
import pandas as pd
from B_lib import load, run

d = load("dev")
L = d.large
P = d.excess_decline <= -0.25
f = pd.read_pickle("cache/history/panel_full.pkl")
f = f[f.month <= "2023-12-31"]
d["usd"] = f.c_currency.reindex(d.index).fillna("USD").replace({"AFN": "USD"}) == "USD"
run(d, "B55", "punished & 1y GP growth gap (delivered - implied) >= +15pts, large", P & (d.gap1 >= 0.15) & L)
run(d, "B56", "[post hoc] punished & market cap/GP own-3y disc <= -0.40, large, USD reporters only",
    P & (d.oh3_l_pgp <= -0.40) & L & d.usd)
