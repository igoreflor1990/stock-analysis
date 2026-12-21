"""RT-audit: A42 point-in-time and data checks (EPS quarter, filing dates, Q4 derivation, units, ADRs)."""
import sys
from pathlib import Path
from datetime import date
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from RT2_common import frame
import A_sue as A

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
rows = []
for per in ["dev", "val"]:
    d = frame(per)
    e = d[d.A42].copy(); e["period"] = per
    rows.append(e)
E = pd.concat(rows)
print("A42 events", len(E), "names", E.symbol.nunique())
print(E.groupby("symbol").size().sort_values(ascending=False).to_string())

# recompute the EPS pair with the filing date and source form/accn for every event
def detail(j, tags):
    """same as A.quarterly but also keep accn and form and whether Q4 was derived"""
    by_acc = {}
    for ns, t in tags:
        node = j.get("facts", {}).get(ns, {}).get(t)
        if not node: continue
        for unit, vals in node["units"].items():
            for v in vals:
                if not v.get("start") or not v.get("filed") or not v.get("accn"): continue
                a = by_acc.setdefault(v["accn"], {"filed": v["filed"], "form": v.get("form"), "vals": {}, "units": {}, "tags": {}})
                k = (A.D(v["start"]), A.D(v["end"]))
                if k not in a["vals"]:
                    a["vals"][k] = v["val"]; a["units"][k] = unit; a["tags"][k] = t
    return by_acc

out = []
for cik, g in E.groupby("cik"):
    j = A.facts(int(cik))
    q = A.quarterly(j, A.EPS)
    acc = detail(j, A.EPS)
    for r in g.itertuples():
        m = r.month.strftime("%Y-%m-%d")
        vis = [(k, v) for k, v in q.items() if v[2] <= m]
        k, v = vis[-1]
        # find source filing(s) for this quarter
        src = [(a["filed"], a["form"], acc_id) for acc_id, a in acc.items() if a["filed"] == v[2]
               and any(abs((e - k).days) <= 12 for (s, e) in a["vals"])]
        src = sorted(src)[0] if src else (None, None, None)
        derived = not any(abs((e - k).days) <= 12 and 80 <= (e - s).days <= 100
                          for a in acc.values() if a["filed"] == v[2] for (s, e) in a["vals"])
        units = {a["units"][kk] for a in acc.values() if a["filed"] == v[2] for kk in a["vals"] if abs((kk[1] - k).days) <= 12}
        out.append({"period": r.period, "symbol": r.symbol, "month": r.month.date(), "q_end": k, "cur": v[0], "prior": v[1],
                    "filed": v[2], "form": src[1], "accn": src[2], "q4_derived": derived, "units": ",".join(sorted(units)),
                    "eps_yoy": r.eps_yoy, "lag_q_end_days": (r.month.date() - k).days, "filed_le_month": v[2] <= m,
                    "mcap_bn": round(r.mcap / 1e9, 1), "d_dil_1y": r.d_dil_1y, "excess_decline": r.excess_decline,
                    "delisted": r.delisted})
O = pd.DataFrame(out)
O.to_pickle("/private/tmp/claude-501/s/807778857753/scratchpad/A42_detail.pkl")
print("\nfiled <= month-end for all events:", O.filed_le_month.all())
print("eps_yoy recomputed sign consistent:", ((O.cur < O.prior) == (O.eps_yoy < 0)).all())
print("forms:", O.form.value_counts().to_dict())
print("Q4 derived share:", O.q4_derived.mean().round(3), " units:", O.units.value_counts().to_dict())
print("lag from quarter end to month-end (days):", O.lag_q_end_days.describe().round(0).to_dict())
samp = O.sample(30, random_state=7).sort_values(["symbol", "month"])
print("\n30 random A42 events:\n", samp[["period", "symbol", "month", "q_end", "cur", "prior", "filed", "form", "q4_derived",
      "units", "mcap_bn", "d_dil_1y", "excess_decline"]].to_string(index=False))
