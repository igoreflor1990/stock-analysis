"""Round 4: what does the revenue surprise add over punished + low dilution? (controls)"""
from A_common import run

M2 = lambda d: d["size"].isin(["mid", "large"])
R = {
 "A33 CONTROL P & >=$2B & dilution <= 2% (no surprise condition)": lambda d: d.P & M2(d) & d.lowdil,
 "A34 CONTROL P & >=$2B & dilution <= 2% & sue_rev <= 0": lambda d: d.P & M2(d) & d.lowdil & (d.sue_rev <= 0),
 "A35 P & >=$2B & dilution <= 2% & sue_rev > 0 & sue_eps > 0": lambda d: d.P & M2(d) & d.lowdil & (d.sue_rev > 0) & (d.sue_eps > 0),
 "A36 P & >=$2B & dilution <= 2% & sue_rev > 0 & sue_eps <= 0": lambda d: d.P & M2(d) & d.lowdil & (d.sue_rev > 0) & (d.sue_eps <= 0),
}
for k, f in R.items():
    run(k, f)
