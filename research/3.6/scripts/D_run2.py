"""Team D round 2 (D11–D20): separate dilution from momentum; unconditional checks; neighbours of D06."""
from D_common import load, run, show
d = load("dev")
P = d.P
lowdil = d.d_dil_1y <= 0.03
acc, sue, dom = d.acc1 > 0, d.sue_oi > 0, d.dom_q > 0
rules = {
    "D11 P & dil1y<=3%": P & lowdil,
    "D12 P & dil<=3% & acc1>0": P & lowdil & acc,
    "D13 P & dil<=3% & acc2>0": P & lowdil & (d.acc2 > 0),
    "D14 P & dil<=3% & n_acc>=2": P & lowdil & (d.n_acc >= 2),
    "D15 P & dil<=3% & sue_rev>0": P & lowdil & (d.sue_rev > 0),
    "D16 P & dil<=3% & acc2>0 & dom_q>-0.02": P & lowdil & (d.acc2 > 0) & (d.dom_q > -0.02),
    "D17 eligible & acc1>0 & dom_q>0 & sue_oi>0 (no P)": acc & dom & sue,
    "D18 eligible & acc2>0 & dil<=3% (no P)": (d.acc2 > 0) & lowdil,
    "D19 D06 with dil1y<=0": P & acc & dom & sue & (d.d_dil_1y <= 0),
    "D20 D06 with dil1y<=5%": P & acc & dom & sue & (d.d_dil_1y <= 0.05),
}
show(run(d, rules, "dev"))
