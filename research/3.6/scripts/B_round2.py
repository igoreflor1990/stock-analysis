"""Team B round 2: around B02 (large caps cheap vs own EV/GP history), dev only."""
import pandas as pd
from B_lib import load, guard, pctm, run

d = load("dev")
L = d.large
oh = d.oh3_l_evgp
d["rel_oh3"] = oh - d.groupby("month").oh3_l_evgp.transform("median")
d["neg_oh3"] = -oh
CH = ["ch3_l_evs", "ch3_l_evgp", "ch3_y_ebit", "ch3_y_fcfsbc", "ch3_y_pe"]
d["comp3"] = pd.concat([pctm(d, c) for c in CH], axis=1).mean(axis=1)
light = (d.i_rev_growth >= 0) & (d.i_d_gm >= -0.03)
run(d, "B11", "EV/sales own-3y discount <= -0.40, large", (d.oh3_l_evs <= -0.40) & L)
run(d, "B12", "EV/GP own-3y discount <= -0.30, large", (oh <= -0.30) & L)
run(d, "B13", "EV/GP own-3y discount <= -0.50, large", (oh <= -0.50) & L)
run(d, "B14", "EV/GP own-3y discount minus month median <= -0.40, large", (d.rel_oh3 <= -0.40) & L)
run(d, "B15", "EV/GP own-3y discount <= -0.40 + light guard (rev g>=0, dGM>=-3pts), large", (oh <= -0.40) & light & L)
run(d, "B16", "EV/GP own-5y discount <= -0.40, large", (d.oh5_l_evgp <= -0.40) & L)
run(d, "B17", "composite own-3y discount top 20% (all-universe rank), large", (pctm(d, "comp3") >= 0.80) & L)
run(d, "B18", "EV/GP own-3y discount <= -0.40, mid", (oh <= -0.40) & (d["size"] == "mid"))
run(d, "B19", "EV/GP own-3y discount <= -0.40 & cheap_evgp top half, large", (oh <= -0.40) & (pctm(d, "cheap_evgp") >= 0.5) & L)
run(d, "B20", "large, top 3 per month by EV/GP own-3y discount (needs <= -0.20)", (oh <= -0.20) & L, rank="neg_oh3", n=3)
