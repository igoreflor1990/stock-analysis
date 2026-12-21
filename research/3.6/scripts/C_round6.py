"""Team C round 6: widen the large-cap net-insider-buying signal to reach >= 30 companies (dev)."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
d = load("dev")
p, L = d.pun, d.large
net = lambda W, k=1.0: (d[f"nb{W}"] >= 1) & (d[f"usd{W}"] > k * d[f"usd_s{W}"])
run(d, "C40 large & punished & net $ buying 12m", L & p & net(365))
run(d, "C41 mcap>=5B & punished & net $ buying 6m", (d.mcap >= 5e9) & p & net(182))
run(d, "C42 large & gate -15% & net $ buying 6m", L & (d.excess_decline <= -0.15) & net(182))
run(d, "C43 large & punished & (net $ 6m OR (bby>=3% & dil<0))", L & p & (net(182) | ((d.bby >= 0.03) & (d.dil < 0))))
run(d, "C44 large & net $ buying 6m (no gate)", L & net(182))
