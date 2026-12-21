"""Round 5 (dev): earnings reaction as the market's test of the fear; sector-driven no-news falls."""
from A_common import run

M2 = lambda d: d["size"].isin(["mid", "large"])
c123 = lambda d: d.car1 + d.car2 + d.car3
R = {
 "A37 P & last earnings CAR >= +5%": lambda d: d.P & (d.car1 >= 0.05),
 "A38 P & >=$2B & last CAR >= +5% & dilution <= 2%": lambda d: d.P & M2(d) & (d.car1 >= 0.05) & d.lowdil,
 "A39 P & >=$2B & share of fall on non-earnings days >= 0.75 & last CAR >= +5%": lambda d: d.P & M2(d) & (d.share_N >= 0.75) & (d.car1 >= 0.05),
 "A40 P & large & last CAR >= 0 & dilution <= 2%": lambda d: d.P & d.large & (d.car1 >= 0) & d.lowdil,
 "A41 P & >=$2B & sum last 3 CARs >= 0 & dilution <= 2%": lambda d: d.P & M2(d) & (c123(d) >= 0) & d.lowdil,
 "A42 P & large & EPS yoy < 0 & dilution <= 2%": lambda d: d.P & d.large & (d.eps_yoy < 0) & d.lowdil,
 "A43 P & >=$2B & industry-rel non-earnings-day fall >= -5% (fell with its industry) & dilution <= 2%":
     lambda d: d.P & M2(d) & (d.irN >= -0.05) & d.lowdil,
 "A44 P & >=$2B & industry-rel fall on ALL days >= -10% (sector-driven) & dilution <= 2%":
     lambda d: d.P & M2(d) & ((d.fall - d.ind) >= -0.10) & d.lowdil,
}
for k, f in R.items():
    run(k, f)
