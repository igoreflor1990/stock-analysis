"""Team C round 3: net insider buying (buyers >= sellers; $ bought > $ sold) — Lakonishok & Lee net purchase idea."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
d = load("dev")
p, L = d.pun, d.large
ML = d["size"].isin(["mid", "large"])
net6 = (d.nb182 >= 1) & (d.nb182 >= d.ns182)
net12 = (d.nb365 >= 1) & (d.nb365 >= d.ns365)
netusd6 = (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
run(d, "C21 punished & buyers>=sellers 6m (all sizes)", p & net6)
run(d, "C22 large & punished & buyers>=sellers 12m", L & p & net12)
run(d, "C23 mid+large & punished & buyers>=sellers 6m", ML & p & net6)
run(d, "C24 punished & $bought>$sold 6m (all sizes)", p & netusd6)
run(d, "C25 large & punished & $bought>$sold 6m", L & p & netusd6)
run(d, "C26 large & buyers>=sellers 6m (no gate)", L & net6)
