"""Team C round 1: baselines + the 10 pre-listed rules on dev."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run

d = load("dev")
p = d.pun
ins = d.nb182 >= 1
print("coverage: months", d.month.min().date(), d.month.max().date(), "names", d.symbol.nunique(), "delisted names", d[d.delisted].symbol.nunique())
run(d, "B0 baseline: punished", p)
run(d, "B1 baseline: punished large", p & d.large)
run(d, "C01 >=1 insider buyer 6m", ins)
run(d, "C02 punished & >=1 insider buyer", p & ins)
run(d, "C03 >=2 insider buyers 6m", d.nb182 >= 2)
run(d, "C04 punished & >=2 insider buyers", p & (d.nb182 >= 2))
run(d, "C05 punished & CEO/CFO buy >=100k 6m", p & (d.ceo182 >= 1e5))
run(d, "C06 punished & insider $ >=0.01% mcap", p & (d.ins_mcap >= 1e-4))
run(d, "C07 punished & buyback yield >=3%", p & (d.bby >= 0.03))
run(d, "C08 punished & bby>=3% & shares fell 1y", p & (d.bby >= 0.03) & (d.dil < 0))
run(d, "C09 punished & >=1 buyer & dil<=0", p & ins & (d.dil <= 0))
run(d, "C10 large & punished & (buyer or bby>=3%)", d.large & p & (ins | (d.bby >= 0.03)))
