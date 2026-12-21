"""Round 6: controls for A42 (dev), then A42 on val (it passed promotion_check)."""
from A_common import run

R = {
 "A45 CONTROL P & large & dilution <= 2%": lambda d: d.P & d.large & d.lowdil,
 "A46 CONTROL P & large & dilution <= 2% & EPS yoy >= 0": lambda d: d.P & d.large & d.lowdil & (d.eps_yoy >= 0),
}
for k, f in R.items():
    run(k, f)
a42 = lambda d: d.P & d.large & (d.eps_yoy < 0) & d.lowdil
run("A42 P & large & EPS yoy < 0 & dilution <= 2%", a42, period="val")
run("A42 [24m]", a42, outcome="x_24m", log=False)
run("A42 [24m]", a42, period="val", outcome="x_24m", log=False)
run("CONTROL A45 val", lambda d: d.P & d.large & d.lowdil, period="val", log=False)
run("CONTROL A46 val", lambda d: d.P & d.large & d.lowdil & (d.eps_yoy >= 0), period="val", log=False)
