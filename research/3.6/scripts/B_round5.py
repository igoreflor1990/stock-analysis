"""Team B round 5: cash-robust own-history measures, earnings-yield history, double cheapness, dev only."""
from B_lib import load, run

d = load("dev")
L = d.large
oh = d.oh3_l_evgp
P = d.excess_decline <= -0.25
d["neg_oh3"] = -oh
run(d, "B39", "market cap/GP own-3y discount <= -0.40, large", (d.oh3_l_pgp <= -0.40) & L)
run(d, "B40", "EV/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large", (oh <= -0.40) & (d.netcash_share < 0.30) & L)
run(d, "B41", "punished large, top 5 per month by EV/GP own-3y discount (needs <= -0.20)", P & (oh <= -0.20) & L, rank="neg_oh3", n=5)
run(d, "B42", "EV/GP own-3y disc <= -0.40 & EV/GP below industry median, large", (oh <= -0.40) & (d.ind_l_evgp <= 0) & L)
run(d, "B43", "after-tax EBIT/mcap >= own 3y median +3pts & > 0, large", (d.oh3_y_pe >= 0.03) & (d.y_pe > 0) & L)
run(d, "B44", "EBIT/EV >= own 3y median +3pts & > 0, large", (d.oh3_y_ebit >= 0.03) & (d.y_ebit > 0) & L)
