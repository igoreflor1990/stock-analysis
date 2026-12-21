"""Team C round 8: delayed insider buying (logged rule) + placebo for C24 (diagnostic: the net-buy flag shuffled among
punished names within each month, 300 draws)."""
import sys
sys.path.insert(0, "research/3.6/scripts")
import numpy as np
import pandas as pd
from C_common import load, run
from pipeline import harness as hz
d = load("dev")
p = d.pun
run(d, "C47 punished & net $ buying 12m & no buy in last 3m", p & (d.nb365 >= 1) & (d.usd365 > d.usd_s365) & (d.nb91 == 0))
flag = (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
obs = hz.assess(d, p & flag)
pp = d[p].dropna(subset=["rel_x_12m"])
rng = np.random.default_rng(0)
ex, ts = [], []
f = flag[pp.index].values
grp = pp.groupby("month").indices
for _ in range(300):
    g = np.zeros(len(pp), bool)
    for idx in grp.values():
        g[idx] = rng.permutation(f[idx])
    m = pd.Series(False, index=d.index); m[pp.index[g]] = True
    r = hz.assess(d, m); ex.append(r["excess_vs_bench"]); ts.append(r["t_yearly"] or 0)
ex, ts = np.array(ex), np.array(ts)
print("observed", obs["excess_vs_bench"], obs["t_yearly"], "| placebo mean", ex.mean().round(4), "95th", np.percentile(ex, 95).round(4),
      "p(ex>=obs)", (ex >= obs["excess_vs_bench"]).mean(), "p(t>=obs)", (ts >= obs["t_yearly"]).mean())
