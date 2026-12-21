"""RT-audit: accuracy of A42's derived Q4 EPS (FY EPS - 9M EPS; EPS is not additive when the share count moves).
Compared with a 3-month Q4 EPS reported directly in any filing (some 10-Ks carry quarterly data), same quarter."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import A_sue as A
from pipeline import harness as hz
ciks = pd.concat([hz.frame("dev"), hz.frame("val")]).cik.unique()
rows = []
for cik in ciks:
    j = A.facts(int(cik))
    if not j:
        continue
    q = A.quarterly(j, A.EPS)
    direct = {}
    for ns, t in A.EPS:
        node = j.get("facts", {}).get(ns, {}).get(t)
        if not node:
            continue
        for u, vals in node["units"].items():
            for v in vals:
                if v.get("start") and 80 <= (A.D(v["end"]) - A.D(v["start"])).days <= 100:
                    direct.setdefault(A.D(v["end"]), v["val"])
    # derived Q4s are the entries whose end has no 3-month value in the first filing; detect: end is a FY end
    for e, (cur, pri, filed) in q.items():
        if e in direct and abs(direct[e] - cur) > 1e-9:
            rows.append({"cik": int(cik), "end": e, "derived": cur, "direct": direct[e], "prior": pri})
R = pd.DataFrame(rows)
R = R[R.prior.notna()]
R["sign_derived"] = np.sign(R.derived - R.prior)
R["sign_direct"] = np.sign(R.direct - R.prior)
print("quarters where the first-filing EPS differs from a directly reported 3-month value:", len(R))
print("abs diff median:", round((R.derived - R.direct).abs().median(), 3), " yoy sign disagreement:",
      int((R.sign_derived != R.sign_direct).sum()), f"({(R.sign_derived != R.sign_direct).mean():.1%})")
