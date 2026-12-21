"""Team B round 3: decompose the large-cap own-history discount (price vs business), dev only."""
from B_lib import load, run

d = load("dev")
L = d.large
oh = d.oh3_l_evgp
P = d.excess_decline <= -0.25
c = (oh <= -0.40) & L
run(d, "B21", "punished (excess decline <= -25%), large [baseline]", P & L)
run(d, "B22", "punished & EV/GP own-3y discount <= -0.40, large", P & c)
run(d, "B23", "NOT punished & EV/GP own-3y discount <= -0.40, large", ~P & c)
run(d, "B24", "EV/GP own-3y discount <= -0.40 & GP growth 1y >= 10%, large", c & (d.g_del1 >= 0.10))
run(d, "B25", "EV/GP own-3y discount <= -0.40 & dilution 3y <= 3%/yr, large", c & (d.d_dil_3y_pa <= 0.03))
run(d, "B26", "EV/GP own-3y discount <= -0.40 & revenue growth >= 5%, large", c & (d.i_rev_growth >= 0.05))
run(d, "B27", "EV/GP own-3y discount <= -0.40 & GM change >= -2pts, large", c & (d.i_d_gm >= -0.02))
run(d, "B28", "EV/GP and EV/sales own-3y discounts both <= -0.40, large", c & (d.oh3_l_evs <= -0.40))
run(d, "B29", "3y growth gap >= +15pts, large", (d.gap3 >= 0.15) & L)
run(d, "B30", "EV/GP own-3y discount <= -0.40 & (FCF-SBC)/EV > 0, large", c & (d.y_fcfsbc > 0))
