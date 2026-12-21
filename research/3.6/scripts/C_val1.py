"""Team C validation (2022-2023) for rules that passed promotion_check on dev. Primary (declared before this run): C24.
C29/C31/C32 are neighbours, read only as a consistency check."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
from pipeline import harness as hz
d = load("val")
print("val months", d.month.min().date(), d.month.max().date(), "names", d.symbol.nunique())
net = lambda W, k=1.0: (d[f"nb{W}"] >= 1) & (d[f"usd{W}"] > k * d[f"usd_s{W}"])
p = d.pun
rules = {"C24 punished & $bought>$sold 6m (all sizes)": p & net(182),
         "C29 gate -20% & net $ buying 6m": (d.excess_decline <= -0.20) & net(182),
         "C31 punished & net $ buying 6m & bought>=$100k": p & net(182) & (d.usd182 >= 1e5),
         "C32 punished & $bought > 2x $sold 6m": p & net(182, 2.0)}
run(d, "VAL-B0 baseline punished", p, period="val")
for k, m in rules.items():
    r = run(d, k, m, period="val")
    print("    by_year", r.get("by_year"), "| 24m", {x: hz.assess(d, m, outcome="x_24m").get(x) for x in ["excess_vs_bench", "precision", "n_events"]})
    for sz in ["small", "mid", "large"]:
        q = hz.assess(d, m & (d["size"] == sz)); print("     ", sz, q.get("n_events"), q.get("n_names"), q.get("excess_vs_bench"), q.get("precision"))
s = d[rules["C24 punished & $bought>$sold 6m (all sizes)"]]
print(s.groupby("symbol").agg(n=("month", "size"), rel=("rel_x_12m", "mean")).sort_values("n", ascending=False).head(25).to_string())
