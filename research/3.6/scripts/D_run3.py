"""Team D round 3 (D21–D32): revenue surprise x low dilution — strength, neighbours, size, freshness."""
from D_common import load, run, show
d = load("dev")
P = d.P
dil = d.d_dil_1y
sr = d.sue_rev
D15 = P & (dil <= 0.03) & (sr > 0)
rules = {
    "D21 P & dil<=3% & sue_rev>0.5": P & (dil <= 0.03) & (sr > 0.5),
    "D22 P & dil<=3% & sue_rev>0 & acc2>0": D15 & (d.acc2 > 0),
    "D23 P & dil<=5% & sue_rev>0": P & (dil <= 0.05) & (sr > 0),
    "D24 P & dil<=1% & sue_rev>0": P & (dil <= 0.01) & (sr > 0),
    "D25 P(-20%) & dil<=3% & sue_rev>0": (d.excess_decline <= -0.20) & (dil <= 0.03) & (sr > 0),
    "D26 P(-35%) & dil<=3% & sue_rev>0": (d.excess_decline <= -0.35) & (dil <= 0.03) & (sr > 0),
    "D27 D15 & large": D15 & (d["size"] == "large"),
    "D28 D15 & mid": D15 & (d["size"] == "mid"),
    "D29 D15 & fresh<=60d": D15 & (d.fresh_days <= 60),
    "D30 D15 & dom_q>-0.03": D15 & (d.dom_q > -0.03),
    "D31 D15 & yoy_0>0": D15 & (d.yoy_0 > 0),
    "D32 P & sue_rev>0 (no dilution filter)": P & (sr > 0),
}
show(run(d, rules, "dev"))
