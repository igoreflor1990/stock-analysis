"""Team C round 7: 'new signal' versions (flag only the first month a company qualifies after 12 months without
qualifying), to reduce repeat counting of the same episode."""
import sys
sys.path.insert(0, "research/3.6/scripts")
import pandas as pd
from C_common import load, run


def first_in(d, m, months=12):
    s = d.loc[m, ["symbol", "month"]].sort_values(["symbol", "month"])
    keep = []
    last = {}
    for i, (sym, mo) in zip(s.index, s.itertuples(index=False)):
        pass
    out = pd.Series(False, index=d.index)
    for sym, g in s.groupby("symbol"):
        prev = None
        for i, mo in zip(g.index, g.month):
            if prev is None or (mo - prev).days > months * 30.5:
                out[i] = True
            prev = mo
    return out


d = load("dev")
p = d.pun
net = (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
run(d, "C45 NEW entry (12m) of C24 punished & net $ buying 6m", first_in(d, p & net))
run(d, "C46 NEW entry (12m) of C41 mcap>=5B & punished & net $ 6m", first_in(d, (d.mcap >= 5e9) & p & net))
