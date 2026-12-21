"""R3b round-3 PRE-REGISTERED test of V7 (from R2a; written into DECISIONS D-054 and the R3b brief before running):
V7 = company-specific part of the fall since the 12-month high = fall - beta x SPY move - industry equal-weight move
(excluding the stock); higher V7 = smaller company-specific fall = hypothesis' better. Within punished eligible names.

Pre-listed variants (nothing else is a decision basis):
 (a) V7 alone: IC, quintiles, left tail (x_12m primary, x_24m secondary).
 (b) V7 as an amber flag on the bottom fifth (largest company-specific falls, within month): flagged vs other punished.
 (c) 50/50 Dilution + V7 (monthly percentiles) vs Dilution alone: IC difference, yearly t; quintiles and tails.
Decision rule (protocol): adopt only if better on dev (yearly t about 2 or more) and not worse on val.
Descriptive only (logged as such): survivors-only vs full panel, delisted share of the flagged fifth.
Inputs: research/3.5/scripts/R3b_derive.py output (scratchpad). Hold-out never read.
"""
import json

import numpy as np
import pandas as pd

from pipeline import evaluate as ev

src = open("research/3.5/scripts/R3b_test.py").read().split("res = {}")[0]  # helper functions only
ns = {}
exec(compile(src, "R3b_test_helpers", "exec"), ns)
build, ic_diff, cont, wpct, double_sort, yearly_t, tails = (ns[k] for k in ["build", "ic_diff", "cont", "wpct",
                                                                           "double_sort", "yearly_t", "tails"])
AG, Q = "R3b", "R3b round-3 pre-registered V7"
OUT = "/private/tmp/claude-501/s/807778857753/scratchpad/r3b_v7.json"


def flag_test(p, flag, oc):
    b = p.dropna(subset=[flag, oc])
    m = b[flag] == 1
    g = ev.group_outcome(b, m, oc)
    diff = (b[m].groupby("month")[oc].mean() - b[~m].groupby("month")[oc].mean()).dropna()
    y, t = yearly_t(diff)
    g.update({"t": t, "by_year": {int(k): round(float(v), 3) for k, v in y.items()},
              "share_out_lose_30pct": round(float((b[~m][oc] < -0.3).mean()), 3),
              "median_out": round(float(b[~m][oc].median()), 4), "share_flagged": round(float(m.mean()), 3),
              "share_flagged_delisted": round(float((b[m].delisted == True).mean()), 3),
              "share_rest_delisted": round(float((b[~m].delisted == True).mean()), 3)})
    return g


res = {}
for period in ["dev", "val"]:
    p = build(period)
    R = res[period] = {"n_rows": len(p), "n_V7": int(p.V7_co_part.notna().sum()),
                       "n_V7_delisted": int(p[p.delisted == True].V7_co_part.notna().sum())}
    # (a)
    R["a_V7"] = cont(p, "V7_co_part", period, Q, "(a) V7 alone (higher = smaller company-specific fall)")
    # (b) amber flag: bottom fifth within month (min 15 names, as in the other tests)
    q = p.groupby("month").V7_co_part.transform(lambda s: s.rank(pct=True) if s.notna().sum() >= 15 else s * np.nan)
    p["flag_b"] = (q <= 0.2).astype(float).where(q.notna())
    R["b_flag"] = {oc: flag_test(p, "flag_b", oc) for oc in ["x_12m", "x_24m"]}
    ev.log_variant(Q, "(b) amber flag: bottom fifth of V7 vs other punished", period, R["b_flag"], agent=AG)
    # (c) Dilution + V7 50/50 vs Dilution alone (same rows)
    p["combo"] = ((wpct(p, "dil") + wpct(p, "V7_co_part")) / 2).where(p.dil.notna() & p.V7_co_part.notna())
    p["dil_c"] = p.dil.where(p.combo.notna())
    R["c"] = {"ic_diff_12m": ic_diff(p, "combo", "dil_c"), "ic_diff_24m": ic_diff(p, "combo", "dil_c", outcome="x_24m"),
              "combo": cont(p, "combo", period, "", "", log=False), "dil_same_rows": cont(p, "dil_c", period, "", "", log=False),
              "double_sort_dil_x_V7": double_sort(p, "V7_co_part")}
    ev.log_variant(Q, "(c) 50/50 Dilution + V7 vs Dilution alone", period,
                   {k: R["c"][k] for k in ["ic_diff_12m", "ic_diff_24m"]} |
                   {"combo_ic": R["c"]["combo"]["x_12m"]["mean_ic"], "dil_ic": R["c"]["dil_same_rows"]["x_12m"]["mean_ic"]},
                   agent=AG)
    # descriptive: survivors only (what round 2 saw, with today's cleaner panel)
    s = p[p.delisted != True]
    R["desc_survivors_only_V7_ic"] = {oc: ev.ic(s, "V7_co_part", oc).get("mean_ic") for oc in ["x_12m", "x_24m"]}
    R["desc_survivors_only_V7_t"] = ev.ic(s, "V7_co_part").get("t_yearly")
    R["desc_corr_V7_fall"] = round(float(p.groupby("month").apply(
        lambda g: g.V7_co_part.rank().corr(g.fall.rank())).mean()), 3)
    ev.log_variant(Q + " (descriptive, not a variant)", "survivors-only V7 IC; V7 vs fall correlation", period,
                   {k: v for k, v in R.items() if k.startswith("desc")}, agent=AG)

json.dump(res, open(OUT, "w"), indent=1, default=str)
for per, R in res.items():
    print("=====", per, R["n_rows"], R["n_V7"], R["n_V7_delisted"])
    a = R["a_V7"]
    for oc in ["x_12m", "x_24m"]:
        print(" (a)", oc, a[oc]["mean_ic"], "t", a[oc]["t"], "pos", a[oc]["pos_years"], "Q", a[oc]["quintiles"], "Q5-Q1",
              a[oc]["q5_q1"], "by yr", a[oc]["by_year"])
    print(" (a) tails", a["tails"])
    for oc, g in R["b_flag"].items():
        print(" (b)", oc, {k: g[k] for k in ["share_flagged", "mean_in", "mean_out", "diff", "t", "median_in", "median_out",
                                            "share_in_lose_30pct", "share_out_lose_30pct", "share_flagged_delisted",
                                            "share_rest_delisted", "by_year"]})
    c = R["c"]
    print(" (c) diff 12m", c["ic_diff_12m"], "\n     diff 24m", c["ic_diff_24m"])
    for k in ["combo", "dil_same_rows"]:
        print("    ", k, {oc: (c[k][oc]["mean_ic"], c[k][oc]["t"], c[k][oc]["quintiles"]) for oc in ["x_12m", "x_24m"]}, c[k]["tails"])
    print("     dsort", c["double_sort_dil_x_V7"])
    print(" desc", {k: v for k, v in R.items() if k.startswith("desc")})
