"""Team D round 4 (D33–D42): refine 'punished, not diluting, revenue growing above its own trend'."""
from D_common import load, run, show
d = load("dev")
P = d.P
dil = d.d_dil_1y
sr = d.sue_rev
g = d.yoy_0 > 0
acqd = d.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
D31 = P & (dil <= 0.03) & (sr > 0) & g
rules = {
    "D33 D31 & not acquisition-distorted": D31 & ~acqd,
    "D34 P & dil<=3% & yoy0>0 & acc2>0": P & (dil <= 0.03) & g & (d.acc2 > 0),
    "D35 D31 & acc1>0": D31 & (d.acc1 > 0),
    "D36 D31 with dil<=2%": P & (dil <= 0.02) & (sr > 0) & g,
    "D37 D31 with dil<=5%": P & (dil <= 0.05) & (sr > 0) & g,
    "D38 D31 with P -30%": (d.excess_decline <= -0.30) & (dil <= 0.03) & (sr > 0) & g,
    "D39 D31 with sue_rev>0.5": P & (dil <= 0.03) & (sr > 0.5) & g,
    "D40 D31 & large": D31 & (d["size"] == "large"),
    "D41 D31 & mid": D31 & (d["size"] == "mid"),
    "D42 D31 & dgm_q>=-0.02": D31 & (d.dgm_q >= -0.02),
}
show(run(d, rules, "dev"))
