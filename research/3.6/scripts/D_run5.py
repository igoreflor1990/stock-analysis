"""Team D round 5 (D43–D47): gross-profit surprise, gross-margin guard on the acceleration version, ranked version."""
from D_common import load, run, show
d = load("dev")
P, dil, sr = d.P, d.d_dil_1y, d.sue_rev
base = P & (dil <= 0.03)
C = base & (sr > 0) & (d.acc2 > 0)
d["rk_sue_rev"] = d.sue_rev.where(base)
rules = {
    "D43 P & dil<=3% & sue_gp>0 & yoy0>0": base & (d.sue_gp > 0) & (d.yoy_0 > 0),
    "D44 P & dil<=3% & sue_rev>0 & acc2>0 & dgm_q>=-0.02": C & (d.dgm_q >= -0.02),
    "D45 P & dil<=3% & sue_rev>0 & sue_gp>0": base & (sr > 0) & (d.sue_gp > 0),
    "D47 P & dil<=3% & sue_rev>0 & acc2>0 & yoy0>0": C & (d.yoy_0 > 0),
}
show(run(d, rules, "dev"))
# D46: portfolio, top 5 by sue_rev among P & dil<=3% (requires sue_rev>0)
from pipeline import harness as hz
from D_common import AGENT
m = base & (sr > 0)
r = hz.assess(d, m, rank="rk_sue_rev", n=5)
r["promotion"] = hz.promotion_check(r)["promote"]
hz.record(AGENT, "D46 top5 by sue_rev within P & dil<=3% & sue_rev>0", "dev", r)
print("D46", {k: r[k] for k in ["n_events", "n_names", "per_month", "excess_vs_bench", "precision", "lose30_vs_spy", "t_yearly", "years_positive", "top_name_share", "promotion"]})
