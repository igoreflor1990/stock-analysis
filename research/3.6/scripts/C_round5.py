"""Team C round 5: net insider buying combined with company-side signals (dilution, buybacks) on dev."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
d = load("dev")
p = d.pun
net6 = (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
net12 = (d.nb365 >= 1) & (d.usd365 > d.usd_s365)
run(d, "C34 punished & net $ buying 6m & dil1y<=2%", p & net6 & (d.dil <= 0.02))
run(d, "C35 punished & net $ buying 6m & bby>=1%", p & net6 & (d.bby >= 0.01))
run(d, "C36 punished & (net $ buying 6m OR (bby>=3% & dil<0))", p & (net6 | ((d.bby >= 0.03) & (d.dil < 0))))
run(d, "C37 punished & net $ buying 12m & >=2 buyers 12m", p & net12 & (d.nb365 >= 2))
run(d, "C38 punished & net $ buying 6m & officer buyer", p & net6 & (d.nb_off182 >= 1))
run(d, "C39 punished & net $ buying 6m & no O/D sales 6m", p & net6 & (d.usd_s182 == 0))
