"""Round 1: the 10 pre-listed rules (written into research/3.6/A_news.md before running)."""
import sys
from A_common import run

P = lambda d: d.P
R = {
 "A01 P & share of fall on non-earnings days >= 0.75": lambda d: d.P & (d.share_N >= 0.75),
 "A02 P & market-adj return on earnings-window days within the fall >= 0": lambda d: d.P & (d.idE >= 0),
 "A03 P & last earnings CAR(-1..+2, vs beta*SPY) >= 0": lambda d: d.P & (d.car1 >= 0),
 "A04 P & last earnings CAR >= 0 & large": lambda d: d.P & (d.car1 >= 0) & d.large,
 "A05 P & idio non-earnings-day fall (vs industry) <= -0.15 & industry-rel earnings-day return >= 0":
     lambda d: d.P & (d.irN <= -0.15) & (d.irE >= 0),
 "A06 P & market-adj earnings-window return >= 0 & large": lambda d: d.P & (d.idE >= 0) & d.large,
 "A07 P & share_N >= 0.75 & last CAR >= 0 & dilution 1y <= 2%":
     lambda d: d.P & (d.share_N >= 0.75) & (d.car1 >= 0) & d.lowdil,
 "A08 NEG CONTROL P & market-adj earnings-window return <= -0.15": lambda d: d.P & (d.idE <= -0.15),
 "A09 P & last CAR >= 0 & last2 CAR sum >= 0 & large & dilution <= 2%":
     lambda d: d.P & (d.car1 >= 0) & (d.car1 + d.car2 >= 0) & d.large & d.lowdil,
}
for k, f in R.items():
    run(k, f)
run("A10 P, top 10 per month by market-adj earnings-window return (idE)", lambda d: d.P, rank="idE", n=10)
run("REF P (punished gate alone)", P, log=False)
run("REF P & large", lambda d: d.P & d.large, log=False)
