"""Team B round 1: the 10 pre-listed rules (B_value.md), dev only."""
import pandas as pd

from B_lib import load, guard, pctm, run

d = load("dev")
G = guard(d)
L = d.large
oh = d.oh3_l_evgp
CH = ["ch3_l_evs", "ch3_l_evgp", "ch3_y_ebit", "ch3_y_fcfsbc", "ch3_y_pe"]
comp = pd.concat([pctm(d, c) for c in CH], axis=1).mean(axis=1)
d["comp3"] = comp
print("coverage: oh3_l_evgp", d.oh3_l_evgp.notna().mean().round(2), "gap1", d.gap1.notna().mean().round(2),
      "gap3", d.gap3.notna().mean().round(2), "guard", G.mean().round(2))

run(d, "B01", "EV/GP own-3y discount <= -0.40", oh <= -0.40)
run(d, "B02", "EV/GP own-3y discount <= -0.40, large", (oh <= -0.40) & L)
run(d, "B03", "EV/GP own-3y discount <= -0.40 + guard", (oh <= -0.40) & G)
run(d, "B04", "EV/GP own-3y discount <= -0.40 + guard, large", (oh <= -0.40) & G & L)
run(d, "B05", "composite own-3y discount top 10% + guard", (pctm(d, "comp3") >= 0.90) & G)
run(d, "B06", "1y growth gap >= +15pts + guard", (d.gap1 >= 0.15) & G)
run(d, "B07", "1y growth gap >= +15pts + guard, large", (d.gap1 >= 0.15) & G & L)
run(d, "B08", "3y growth gap >= +15pts + guard", (d.gap3 >= 0.15) & G)
run(d, "B09", "EV/GP own-3y discount <= -0.30 & cheap_evgp top third + guard",
    (oh <= -0.30) & (pctm(d, "cheap_evgp") >= 2 / 3) & G)
run(d, "B10", "(FCF-SBC)/EV >= own 3y median +3pts & >= 4% + guard",
    (d.oh3_y_fcfsbc >= 0.03) & (d.y_fcfsbc >= 0.04) & G)
