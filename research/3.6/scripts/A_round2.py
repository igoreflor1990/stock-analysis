"""Round 2 (after diagnostics A_diag.py): earnings surprise vs punishment, by size."""
from A_common import run

L = lambda d: d.large
M2 = lambda d: d["size"].isin(["mid", "large"])
R = {
 "A11 P & large & revenue growth acceleration (rev_acc) > 0": lambda d: d.P & L(d) & (d.rev_acc > 0),
 "A12 P & rev_acc > 0 (all sizes)": lambda d: d.P & (d.rev_acc > 0),
 "A13 P & large & EPS yoy (latest quarter, same-filing) < 0": lambda d: d.P & L(d) & (d.eps_yoy < 0),
 "A14 P & large & revenue yoy > 0 & EPS yoy < 0 (investment-phase)": lambda d: d.P & L(d) & (d.rev_yoy > 0) & (d.eps_yoy < 0),
 "A15 P & large & rev_acc > 0 & EPS yoy < 0": lambda d: d.P & L(d) & (d.rev_acc > 0) & (d.eps_yoy < 0),
 "A16 P & >=$2B & revenue yoy > 0 & EPS yoy < 0": lambda d: d.P & M2(d) & (d.rev_yoy > 0) & (d.eps_yoy < 0),
 "A17 P & large & rev_yoy > 0 & EPS yoy < 0 & dilution <= 2%": lambda d: d.P & L(d) & (d.rev_yoy > 0) & (d.eps_yoy < 0) & d.lowdil,
 "A18 P & large & sum last 3 earnings CARs >= 0": lambda d: d.P & L(d) & (d.car1 + d.car2 + d.car3 >= 0),
 "A19 P & large & rev_yoy > 0 & EPS yoy < 0 & last 3 CARs sum >= 0":
     lambda d: d.P & L(d) & (d.rev_yoy > 0) & (d.eps_yoy < 0) & (d.car1 + d.car2 + d.car3 >= 0),
 "A20 P & >=$2B & rev_acc > 0 & sue_rev > 0 & dilution <= 2%": lambda d: d.P & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
}
for k, f in R.items():
    run(k, f)
