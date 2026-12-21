"""Val (2022-2023) for rules that passed harness.promotion_check on dev: A20, A28, A31."""
from A_common import run

M2 = lambda d: d["size"].isin(["mid", "large"])
R = {
 "A20 P & >=$2B & rev_acc > 0 & sue_rev > 0 & dilution <= 2%": lambda d: d.P & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil,
 "A28 A20 & share of fall on non-earnings days >= 0.5": lambda d: d.P & M2(d) & (d.rev_acc > 0) & (d.sue_rev > 0) & d.lowdil & (d.share_N >= 0.5),
 "A31 A20 dropping rev_acc (sue_rev > 0 only)": lambda d: d.P & M2(d) & (d.sue_rev > 0) & d.lowdil,
}
for k, f in R.items():
    run(k, f, period="val")
    run(k + " [24m]", f, period="val", outcome="x_24m", log=False)
run("CONTROL A34 val (sue_rev <= 0)", lambda d: d.P & M2(d) & d.lowdil & (d.sue_rev <= 0), period="val", log=False)
run("CONTROL A33 val", lambda d: d.P & M2(d) & d.lowdil, period="val", log=False)
