"""Team D: the 11 pre-listed rules (D00–D10) on dev."""
from D_common import load, run, show

d = load("dev")
P = d.P
acc, sue, dom, dgm = d.acc1 > 0, d.sue_oi > 0, d.dom_q > 0, d.dgm_q > 0
D05 = P & acc & dom & sue
rules = {
    "D00 P alone": P,
    "D01 P & acc1>0": P & acc,
    "D02 P & sue_oi>0": P & sue,
    "D03 P & sue_ni>1": P & (d.sue_ni > 1),
    "D04 P & dom_q>0 & dgm_q>0": P & dom & dgm,
    "D05 P & acc1>0 & dom_q>0 & sue_oi>0": D05,
    "D06 D05 & dil1y<=3%": D05 & (d.d_dil_1y <= 0.03),
    "D07 D05 & large": D05 & (d["size"] == "large"),
    "D08 P & yoy0>yoy1>yoy2 & yoy0>0": P & (d.yoy_0 > d.yoy_1) & (d.yoy_1 > d.yoy_2) & (d.yoy_0 > 0),
    "D09 P & comp3 top third": P & (d.comp3 >= 2 / 3),
    "D10 D05 & fresh<=60d": D05 & (d.fresh_days <= 60),
}
show(run(d, rules, "dev"))
