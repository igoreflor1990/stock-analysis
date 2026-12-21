"""One-time sealed test of the D-058 locked specification on US non-tech companies (2012-01..2025-11 signal months)."""
import json
import numpy as np
import pandas as pd
from pipeline import evaluate as ev, harness as hz
from pipeline.settings import CACHE

SPEC = ("D-058 locked spec: BASE = eligible & excess_decline<=-0.25 & mcap>=1e10 & d_dil_1y<=0.02; "
        "A42 = BASE & eps_yoy<0 (A_sue first-filing values); harness same-month same-size benchmark; "
        "pass = A42 12m excess>0, yearly t>=2, precision>0.52; 24m same sign; A42 beats BASE rows it does not flag")
p = ev.sealed_check(SPEC)
p = p[(p.month >= "2012-01-01") & (p.month <= "2025-11-30")]
d = ev.eligible(p).copy()
d["delisted"] = d.get("delisted", False)
d["delisted"] = d.delisted.fillna(False).astype(bool)
d["size"] = pd.cut(d.mcap, [0, 2e9, 1e10, np.inf], labels=["small", "mid", "large"], right=False)
for oc in ["x_12m", "x_24m"]:
    d[f"bench_{oc}"] = d.groupby(["month", "size"], observed=True)[oc].transform("mean")
    d[f"rel_{oc}"] = d[oc] - d[f"bench_{oc}"]
f = pd.read_pickle(CACHE / "history" / "sealed" / "A42_features.pkl")[["symbol", "month", "eps_yoy"]]
d = d.merge(f, on=["symbol", "month"], how="left")
d.index = range(len(d))
dil = pd.to_numeric(d.d_dil_1y, errors="coerce")
base = (d.excess_decline <= -0.25) & (d.mcap >= 1e10) & (dil <= 0.02)
a42 = base & (d.eps_yoy < 0)
res = {}
for oc in ["x_12m", "x_24m"]:
    for name, m in [("BASE", base), ("A42", a42)]:
        res[f"{name} {oc}"] = hz.assess(d, m, outcome=oc)
    # A42 vs BASE rows it does not flag, same month (all large)
    other = d[base & ~a42].groupby("month")[oc].mean()
    s = d[a42].dropna(subset=[oc])
    diff = (s.groupby("month")[oc].mean() - other).dropna()
    y = diff.groupby(diff.index.year).mean()
    res[f"A42 minus BASE-unflagged {oc}"] = {"mean": round(float(diff.mean()), 4), "months": int(diff.size),
        "t_yearly": round(float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), 2), "years_positive": f"{int((y>0).sum())}/{len(y)}",
        "by_year": {int(k): round(float(v), 3) for k, v in y.items()}}
r12, r24, dd = res["A42 x_12m"], res["A42 x_24m"], res["A42 minus BASE-unflagged x_12m"]
res["PASS"] = bool(r12["excess_vs_bench"] > 0 and (r12["t_yearly"] or 0) >= 2 and r12["precision"] > 0.52
                   and r24["excess_vs_bench"] > 0 and dd["mean"] > 0)
# descriptive slices (not part of pass/fail)
desc = {}
for lab, m in {"no delisted": a42 & ~d.delisted, "2012-2021": a42 & (d.month <= "2021-12-31"),
               "2022-2025": a42 & (d.month >= "2022-01-01")}.items():
    desc[lab] = {k: v for k, v in hz.assess(d, m).items() if k != "by_year"}
for sec in sorted(d.sector.dropna().unique()):
    r = hz.assess(d, a42 & (d.sector == sec))
    desc[f"sector {sec}"] = {k: r.get(k) for k in ["n_events", "n_names", "excess_vs_bench", "precision", "t_yearly"]}
res["descriptive"] = desc
hz.record("main", "SEALED TEST D-058", "sealed", res, question="sealed")
(CACHE / "history" / "sealed" / "sealed_result.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res, indent=1, default=str))
