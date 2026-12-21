"""Team D: val read of D53 (profitability guard). VAL-INFORMED (written after D22/D31/D42/D48/D50 failed on val)."""
from pipeline import harness as hz
from D_common import run, show
from D_run6 import prep
from D_run7 import rules

v = prep("val")
R = {k: m for k, m in rules(v).items() if k.startswith("D53")}
show(run(v, {k + " [val-informed]": m for k, m in R.items()}, "val"))
for k, m in R.items():
    r = hz.assess(v, m)
    print(k, r["by_year"], {s: (hz.assess(v, m & (v["size"] == s)).get("excess_vs_bench"), hz.assess(v, m & (v["size"] == s)).get("precision")) for s in ["small", "mid", "large"]})
    print(v[m].symbol.value_counts().head(10).to_dict())
