"""Team B round 8: P/GP own-history discount combined with the punished gate or low dilution, dev only."""
import pandas as pd
from B_lib import load, run

d = load("dev")
L = d.large
P = d.excess_decline <= -0.25
c = d.oh3_l_pgp
lg = d[L]
d["score52"] = pd.concat([(-lg.oh3_l_pgp).groupby(lg.month).rank(pct=True),
                          (-lg.d_dil_3y_pa).groupby(lg.month).rank(pct=True)], axis=1).mean(axis=1)
run(d, "B52", "large, top 5/month by mean pct (within large) of P/GP own-3y discount and low dilution; needs disc <= -0.20",
    (c <= -0.20) & L & d.score52.notna(), rank="score52", n=5)
run(d, "B53", "punished & market cap/GP own-3y disc <= -0.40, large", P & (c <= -0.40) & L)
run(d, "B54", "punished & market cap/GP own-3y disc <= -0.30, large", P & (c <= -0.30) & L)
