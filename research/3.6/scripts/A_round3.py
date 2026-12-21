"""Round 3: neighbourhood of A20 on dev (robustness before touching val), plus news-split add-ons."""
from A_common import run

M2 = lambda d: d["size"].isin(["mid", "large"])
base = lambda d: d.P & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0)
R = {
 "A21 A20 without dilution filter": lambda d: base(d),
 "A22 A20 all sizes": lambda d: d.P & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A23 A20 with sue_rev > 0.5 and rev_acc > 0.02": lambda d: d.P & M2(d) & (d.rev_acc > 0.02) & (d.sue_rev > 0.5) & d.lowdil,
 "A24 A20 with dilution <= 0 (net shrink)": lambda d: base(d) & (d.d_dil_1y <= 0),
 "A25 A20 with punished gate -20%": lambda d: (d.excess_decline <= -0.20) & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A26 A20 with punished gate -35%": lambda d: (d.excess_decline <= -0.35) & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A27 A20 & last earnings CAR >= 0": lambda d: base(d) & d.lowdil & (d.car1 >= 0),
 "A28 A20 & share of fall on non-earnings days >= 0.5": lambda d: base(d) & d.lowdil & (d.share_N >= 0.5),
 "A29 A20 large only": lambda d: d.P & d.large & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A30 A20 mid only": lambda d: d.P & (d["size"] == "mid") & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A31 A20 dropping rev_acc (sue_rev > 0 only)": lambda d: d.P & M2(d) & (d.sue_rev > 0) & d.lowdil,
 "A32 A20 dropping sue_rev (rev_acc > 0 only)": lambda d: d.P & M2(d) & (d.rev_acc > 0) & d.lowdil,
}
for k, f in R.items():
    run(k, f)
run("A20 (repeat, 24m outcome)", lambda d: base(d) & d.lowdil, outcome="x_24m", log=False)
