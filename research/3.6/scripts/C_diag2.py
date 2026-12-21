"""Team C diagnostics for C24 (same rule, no new rule): by year, size, 24m, top names, without delisted."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load
from pipeline import harness as hz
d = load("dev")
m = d.pun & (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
r = hz.assess(d, m); print(r["by_year"])
print("24m", {k: hz.assess(d, m, outcome="x_24m")[k] for k in ["excess_vs_bench", "precision", "t_yearly", "years_positive"]})
for sz in ["small", "mid", "large"]:
    r = hz.assess(d, m & (d["size"] == sz)); print(sz, r.get("n_events"), r.get("n_names"), r.get("excess_vs_bench"), r.get("precision"), r.get("t_yearly"))
s = d[m]
print(s.symbol.value_counts().head(15).to_string())
r = hz.assess(d, m & ~d.delisted); print("no delisted", r["excess_vs_bench"], r["precision"], r["t_yearly"])
top = s.symbol.value_counts().index[:5]
r = hz.assess(d, m & ~d.symbol.isin(top)); print("no top5", r["excess_vs_bench"], r["precision"], r["t_yearly"])
print("ratio bought/sold among flagged:", (s.usd182 / (s.usd_s182 + 1)).describe())
print("share with zero sales", (s.usd_s182 == 0).mean())
