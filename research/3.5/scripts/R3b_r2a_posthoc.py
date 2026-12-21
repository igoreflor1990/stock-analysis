"""R3b (rerun of R2a post-hoc on the full panel) post-hoc checks (NOT pre-listed; logged as post-hoc, used only to describe, never to pick a winner):
(a) does the company-specific part (V7) survive controlling for fall depth? (b) does it add to Dilution?
(c) is V7 just T1's 'fall vs own industry' (no beta)? (d) 24-month version of the combos."""
import importlib.util
import json
import sys

import numpy as np
import pandas as pd

from pipeline import evaluate as ev

spec = importlib.util.spec_from_file_location("t", "research/3.5/scripts/R3b_test.py")
sys.argv = ["x"]
src = open("research/3.5/scripts/R3b_test.py").read().split("res = {}")[0]  # helper functions only
ns = {}
exec(compile(src, "R2a_test_helpers", "exec"), ns)
build, rank_reg, ic_diff, cont, wpct, double_sort = (ns[k] for k in ["build", "rank_reg", "ic_diff", "cont", "wpct",
                                                                    "double_sort"])
out = {}
for period in ["dev", "val"]:
    p = build(period)
    p["xs_ind_noBeta"] = p.ret_from_high - p.ind_since_hi
    r = out[period] = {}
    r["fall+V7"] = rank_reg(p, "V7_co_part", other="fall")
    r["fall+V7_24m"] = rank_reg(p, "V7_co_part", other="fall", outcome="x_24m")
    r["dil+V7"] = rank_reg(p, "V7_co_part")
    r["dil+V7_24m"] = rank_reg(p, "V7_co_part", outcome="x_24m")
    r["fall+ind_part"] = rank_reg(p, "ind_part", other="fall")  # higher ind_part = industry fell less
    p["combo7"] = ((wpct(p, "dil") + wpct(p, "V7_co_part")) / 2).where(p.dil.notna() & p.V7_co_part.notna())
    p["dil_c"] = p.dil.where(p.combo7.notna())
    r["combo7_vs_dil"] = ic_diff(p, "combo7", "dil_c")
    r["combo7_vs_dil_24m"] = ic_diff(p, "combo7", "dil_c", outcome="x_24m")
    r["combo7_ic"] = cont(p, "combo7", period, "", "", log=False)
    r["dsort_dil_V7"] = double_sort(p, "V7_co_part")
    r["xs_ind_noBeta"] = cont(p, "xs_ind_noBeta", period, "", "", log=False)["x_12m"]
    r["corr_V7_xsind"] = round(float(p.groupby("month").apply(
        lambda g: g.V7_co_part.rank().corr(g.xs_ind_noBeta.rank())).mean()), 3)
    # V5 / V8 medians at 24m (mean vs median check)
    for v in ["V5_improved", "V8_sectorwide"]:
        b = p.dropna(subset=[v, "x_24m"])
        r[v + "_24m_median_in_out"] = (round(float(b[b[v] == 1].x_24m.median()), 3),
                                        round(float(b[b[v] == 0].x_24m.median()), 3))
    # does V7 work outside 2022? (val split already by year); share of fall explained, by year
    r["co_share_by_year"] = {int(k): round(float(v), 3) for k, v in
                             p.groupby(p.month.dt.year).co_share.median().items()}
    for k in ["fall+V7", "fall+V7_24m", "dil+V7", "dil+V7_24m", "fall+ind_part", "combo7_vs_dil", "combo7_vs_dil_24m"]:
        ev.log_variant("R3b R2a-rerun post-hoc (not pre-listed)", k, period, r[k], agent="R3b")
json.dump(out, open("/private/tmp/claude-501/s/807778857753/scratchpad/r3b_r2a_posthoc.json", "w"), indent=1, default=str)
for per, r in out.items():
    print("=====", per)
    for k, v in r.items():
        if isinstance(v, dict) and "b_sig" in v:
            print(f"{k:22s} other {v['b_other']:+.3f} (t {v['b_other_t']}) sig {v['b_sig']:+.3f} (t {v['b_sig_t']}) "
                  f"sig by yr {v['b_sig_by_year']}")
        elif k == "combo7_ic":
            print(k, {oc: (v[oc]["mean_ic"], v[oc]["t"], v[oc]["q5_q1"]) for oc in ["x_12m", "x_24m"]}, v["tails"])
        else:
            print(k, v)
