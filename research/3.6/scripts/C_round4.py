"""Team C round 4: neighbours of C24 (net $ insider buying while punished) on dev."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
d = load("dev")
p = d.pun
net = lambda W, k=1.0: (d[f"nb{W}"] >= 1) & (d[f"usd{W}"] > k * d[f"usd_s{W}"])
run(d, "C27 punished & net $ buying 3m", p & net(91))
run(d, "C28 punished & net $ buying 12m", p & net(365))
run(d, "C29 gate -20% & net $ buying 6m", (d.excess_decline <= -0.20) & net(182))
run(d, "C30 gate -35% & net $ buying 6m", (d.excess_decline <= -0.35) & net(182))
run(d, "C31 punished & net $ buying 6m & bought>=$100k", p & net(182) & (d.usd182 >= 1e5))
run(d, "C32 punished & $bought > 2x $sold 6m", p & net(182, 2.0))
run(d, "C33 net $ buying 6m (no gate)", net(182))
