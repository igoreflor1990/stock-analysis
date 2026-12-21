"""Round 7 (dev): neighbourhood of A42, and A42 combined with the news split."""
from A_common import run

L = lambda d: d.large
R = {
 "A47 A42 with EPS yoy < -10%": lambda d: d.P & L(d) & (d.eps_yoy < -0.10) & d.lowdil,
 "A48 A42 with >=$2B instead of large": lambda d: d.P & d["size"].isin(["mid", "large"]) & (d.eps_yoy < 0) & d.lowdil,
 "A49 A42 with dilution <= 5%": lambda d: d.P & L(d) & (d.eps_yoy < 0) & (d.d_dil_1y <= 0.05),
 "A50 A42 with dilution <= 0": lambda d: d.P & L(d) & (d.eps_yoy < 0) & (d.d_dil_1y <= 0),
 "A51 A42 with punished gate -20%": lambda d: (d.excess_decline <= -0.20) & L(d) & (d.eps_yoy < 0) & d.lowdil,
 "A52 A42 with punished gate -35%": lambda d: (d.excess_decline <= -0.35) & L(d) & (d.eps_yoy < 0) & d.lowdil,
 "A53 A42 with EPS SUE < 0 instead of EPS yoy < 0": lambda d: d.P & L(d) & (d.sue_eps < 0) & d.lowdil,
 "A54 A42 & revenue yoy > 0 (investment phase)": lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil & (d.rev_yoy > 0),
 "A55 A42 & revenue yoy <= 0 (cyclical downturn)": lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil & (d.rev_yoy <= 0),
 "A56 A42 & share of fall on non-earnings days >= 0.5": lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil & (d.share_N >= 0.5),
 "A57 A42 & last earnings CAR >= 0": lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil & (d.car1 >= 0),
}
for k, f in R.items():
    run(k, f)
