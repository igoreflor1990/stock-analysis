"""Team C diagnostics (not new rules): by-year detail for logged rules; event counts by size."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
from pipeline import harness as hz
d = load("dev")
p, ins = d.pun, d.nb182 >= 1
for nm, m in [("C02", p & ins), ("C07", p & (d.bby >= 0.03)), ("C08", p & (d.bby >= 0.03) & (d.dil < 0)), ("C10", d.large & p & (ins | (d.bby >= 0.03)))]:
    r = hz.assess(d, m); print(nm, r["by_year"])
    for sz in ["small", "mid", "large"]:
        r = hz.assess(d, m & (d["size"] == sz)); print("   ", sz, r.get("n_events"), r.get("excess_vs_bench"), r.get("precision"), r.get("t_yearly"))
