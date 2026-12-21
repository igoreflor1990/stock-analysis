"""Team D robustness descriptives on dev for leading candidates (same rules on subsets; not new rules, not logged)."""
import pandas as pd
from pipeline import harness as hz
from D_common import load
d = load("dev")
P, dil, sr, g = d.P, d.d_dil_1y, d.sue_rev, d.yoy_0 > 0
A = P & (dil <= 0.03) & (sr > 0) & g
B = A & (d.dgm_q >= -0.02)
C = P & (dil <= 0.03) & (sr > 0) & (d.acc2 > 0)
for nm, m in [("A=D31", A), ("B=D42", B), ("C=D22", C)]:
    r = hz.assess(d, m)
    print(nm, "by_year", r["by_year"])
    s = d[m]
    top = s.symbol.value_counts()
    print("  top names", top.head(8).to_dict())
    for lab, sub in [("no delisted", ~d.delisted), ("only delisted", d.delisted)]:
        rr = hz.assess(d, m & sub); print(f"  {lab}: ex {rr.get('excess_vs_bench')} prec {rr.get('precision')} t {rr.get('t_yearly')} n {rr.get('n_events')}")
    for k in [5, 10]:
        rr = hz.assess(d, m & ~d.symbol.isin(top.index[:k])); print(f"  without top {k}: ex {rr['excess_vs_bench']} prec {rr['precision']} t {rr['t_yearly']}")
    for half, sub in [("2012-16", d.month <= "2016-12-31"), ("2017-21", d.month > "2016-12-31")]:
        rr = hz.assess(d, m & sub); print(f"  {half}: ex {rr['excess_vs_bench']} prec {rr['precision']} t {rr['t_yearly']} n {rr['n_events']}")
    # first-flag only (new entries): month where flagged but not flagged the prior month
    f = s.sort_values("month").groupby("symbol").month.diff().dt.days.fillna(999) > 40
    first = pd.Series(False, index=d.index); first[s.index[f.values]] = True
    rr = hz.assess(d, first); print(f"  first-flag events only: ex {rr['excess_vs_bench']} prec {rr['precision']} t {rr['t_yearly']} n {rr['n_events']}")
    # winsorized mean of events
    x = s.rel_x_12m.dropna().clip(-1, 1); print("  event mean clipped +-100%:", round(x.mean(), 4), " cap +100% outcome:", round(s.rel_x_12m.clip(upper=1).mean(), 4))
    print("  industries:", s.industry.value_counts().head(6).to_dict())
