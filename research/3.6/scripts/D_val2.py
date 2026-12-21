"""Team D: val read of D48 and D50 (promoted on dev). VAL-INFORMED: written after the parent rules failed on val."""
from pipeline import harness as hz
from D_common import run, show
from D_run6 import prep, rules

v = prep("val")
R = {k: m for k, m in rules(v).items() if k[:3] in ("D48", "D50")}
show(run(v, {k + " [val-informed]": m for k, m in R.items()}, "val"))
for k, m in R.items():
    r = hz.assess(v, m)
    print(k, r["by_year"], {s: hz.assess(v, m & (v["size"] == s)).get("excess_vs_bench") for s in ["small", "mid", "large"]})
