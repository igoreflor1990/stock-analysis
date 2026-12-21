"""R3b (rerun of T2 on the full panel incl. delisted) Q3: do the Stabilization labels (current Balanced rules, Strict, Loose) and the A1 falling-knife flag separate outcomes?"""
import pandas as pd

import R3b_common as c
from pipeline import evaluate as e

rows = []
for period in ["dev", "val"]:
    p = c.load(period)
    for setname in ["punished", "eligible"]:
        d = p[p[setname]]
        groups = []
        for scheme in ["balanced", "strict", "loose"]:
            for L in ["Still falling", "Mixed", "Basing", "Recovering"]:
                groups.append((f"L0-{scheme}" if scheme == "balanced" else f"A{2 if scheme == 'strict' else 3}-{scheme}", L, d[f"lab_{scheme}"] == L))
            groups.append((f"L0-{scheme}" if scheme == "balanced" else f"A{2 if scheme == 'strict' else 3}-{scheme}", "Basing+Recovering", d[f"lab_{scheme}"].isin(["Basing", "Recovering"])))
        groups.append(("A1-knife", "knife", d.knife_a1 == 1))
        for scheme, L, m in groups:
            for o in ["x_12m", "x_24m"]:
                g = e.group_outcome(d, m, o)
                a = d[m].groupby("month")[o].mean(); b = d[~m].groupby("month")[o].mean()
                diff = (a - b).dropna()
                mu, t, yr = c.yearly_t(diff)
                r = {"set": setname, **g, "share_of_set": round(float(m.mean()), 3), "diff_t_yearly": t, "diff_by_year": yr}
                e.log_variant(f"R3b T2rerun-Q3 labels ({setname})", f"{scheme}: {L} vs rest -> {o}", period, r, agent="R3b")
                rows.append({"period": period, "set": setname, "scheme": scheme, "label": L, "out": o, "share": r["share_of_set"], "n": g["n_obs"],
                             "mean_in": g["mean_in"], "mean_out": g["mean_out"], "diff": g["diff"], "t": t, "median_in": g["median_in"],
                             "lose30_in": g["share_in_lose_30pct"], "lose30_out": round(float((d.loc[~m, o] < -0.3).mean()), 3)})
t = pd.DataFrame(rows)
t.to_csv(e.H / "r3b_q3.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(t[t.out == "x_12m"].to_string())
print(t[(t.out == "x_24m") & (t.set == "punished")].to_string())
