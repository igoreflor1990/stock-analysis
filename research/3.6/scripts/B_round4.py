"""Team B round 4: cheaper than own history while delivering like own history, dev only."""
from B_lib import load, run

d = load("dev")
L = d.large
oh = d.oh3_l_evgp
P = d.excess_decline <= -0.25
print("slope_g by year:", d.groupby(d.month.dt.year).slope_g.mean().round(2).to_dict())
gown = d.dg_own >= -0.05
mown = d.dgm_own >= -0.02
run(d, "B31", "EV/GP own-3y disc <= -0.40 & rev growth >= own 3y median -5pts, large", (oh <= -0.40) & gown & L)
run(d, "B32", "EV/GP own-3y disc <= -0.30 & rev growth >= own med -5pts & GM >= own med -2pts, large", (oh <= -0.30) & gown & mown & L)
run(d, "B33", "EV/GP own-3y disc <= -0.40 & rev growth >= own med -5pts & GM >= own med -2pts, all sizes", (oh <= -0.40) & gown & mown)
run(d, "B34", "punished & EV/GP own-3y disc <= -0.30 & rev growth >= own med -5pts, large", P & (oh <= -0.30) & gown & L)
run(d, "B35", "EV/GP own-3y disc <= -0.30 & dilution 3y <= 3%/yr, large", (oh <= -0.30) & (d.d_dil_3y_pa <= 0.03) & L)
run(d, "B36", "growth-adjusted own-3y EV/GP disc <= -0.40, large", (d.oh3_adj <= -0.40) & L)
run(d, "B37", "growth-adjusted own-3y EV/GP disc <= -0.40, all sizes", d.oh3_adj <= -0.40)
run(d, "B38", "growth-adjusted own-3y EV/GP disc <= -0.30, large", (d.oh3_adj <= -0.30) & L)
