"""T3 Q1–Q4: individual parts of Intact, Cheap, Quality, Dilution; dev and val; punished and all eligible."""
import json

import numpy as np
import pandas as pd

import R3a_T3_common as T
import R3a_common as RC

OUT = {}


def run(p, sig, q, variant, per, sets=("punished", "all")):
    for s in sets:
        d = p[p.punished] if s == "punished" else p
        r = T.evaluate_signal(d, sig, q, f"{variant} [{s}]", per)
        OUT[(q, variant, per, s)] = r
        print(f"{per:3} {s:8} {variant:45} {T.fmt(r)}")


for per in ["dev", "val"]:
    p = T.prepare(per)
    print(f"\n===== {per}: rows {len(p)}, punished {p.punished.sum()}")
    # ---- Q1 Intact
    q = "T3-Q1 intact parts"
    for c in T.INTACT_CHANGE + T.INTACT_LEVEL:
        run(p, c, q, c, per)
    p = T.add_pcts(p, T.INTACT_CHANGE + T.INTACT_LEVEL + [c + "_norule" for c in
                    ["i_d_rev_growth", "i_q_break", "i_billings_growth_gap", "i_rpo_growth_gap"]] + ["neg_receivables_gap_norule"])
    p["intact_change"] = T.mean_avail(p, ["r_" + c for c in T.INTACT_CHANGE])
    p["intact_level"] = T.mean_avail(p, ["r_" + c for c in T.INTACT_LEVEL])
    p["intact_both"] = T.mean_avail(p, ["r_" + c for c in T.INTACT_CHANGE + T.INTACT_LEVEL])
    nr = ["i_d_rev_growth_norule", "i_d_gm", "i_d_om", "i_d_fcf_sbc_m", "i_d_oe_m", "i_q_break_norule",
          "i_billings_growth_gap_norule", "i_rpo_growth_gap_norule", "neg_receivables_gap_norule"]
    p["intact_change_norule"] = T.mean_avail(p, ["r_" + c for c in nr])
    for c in ["intact_change", "intact_level", "intact_both", "intact_change_norule",
              "i_d_rev_growth_norule", "i_q_break_norule"]:
        run(p, c, q, c, per)
    pun = p[p.punished]
    for a, b in [("intact_change", "intact_level"), ("intact_change", "intact_change_norule"),
                 ("intact_both", "intact_change")]:
        d = T.ic_diff(pun, a, b)
        OUT[(q, f"diff {a} - {b}", per, "punished")] = d
        T.ev.log_variant(q, RC.variant_suffix() + f"diff {a} - {b} [punished]", per, d, agent=RC.AGENT)
        print(f"{per} diff {a} - {b}: {d}")
    dist = p.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
    for s, d in [("punished", pun), ("all", p)]:
        m = dist.loc[d.index]
        g = T.ev.group_outcome(d, m)
        OUT[(q, "acquisition_distorted group", per, s)] = g
        T.ev.log_variant(q, RC.variant_suffix() + f"acquisition_distorted vs not [{s}]", per, g, agent=RC.AGENT)
        print(f"{per} {s} distorted vs not: {g}")
    # ---- Q2 Cheap
    q = "T3-Q2 cheap"
    for c in ["ebit_ev", "fcfsbc_ev", "cheap_evgp", "ebit_ev_ind", "fcfsbc_ev_ind", "cheap_evgp_ind"]:
        run(p, c, q, c, per)
    neg = p[p.u_ebit <= 0]
    for c in ["cheap_evgp", "cheap_evgp_ind"]:
        for s, d in [("punished", neg[neg.punished]), ("all", neg)]:
            r = T.evaluate_signal(d, c, q, f"{c} negEBIT-only [{s}]", per, min_n=10)
            OUT[(q, c + " negEBIT", per, s)] = r
            print(f"{per:3} {s:8} {c + ' negEBIT-only (min_n 10)':45} {T.fmt(r)}")
    for c in ["ebit_ev", "fcfsbc_ev"]:
        p[c + "_blend"] = pd.concat([T.pct(p, c), T.pct(p, c + "_ind")], axis=1).mean(axis=1)
        run(p, c + "_blend", q, c + "_blend", per)
    for mode in "URB":
        p["cheap_" + mode] = T.cheap_composite(p, mode)
        run(p, "cheap_" + mode, q, f"cheap composite {mode}", per)
    usd = p[p.c_currency == "USD"]
    for c in ["ebit_ev", "fcfsbc_ev", "cheap_B"]:
        r = T.evaluate_signal(usd[usd.punished], c, q, f"{c} USD filers only [punished]", per)
        OUT[(q, c + " USD only", per, "punished")] = r
        print(f"{per:3} punished {c + ' USD only':45} {T.fmt(r)}")
    pun = p[p.punished]
    for a, b in [("cheap_R", "cheap_U"), ("cheap_B", "cheap_U"), ("ebit_ev_ind", "ebit_ev"), ("fcfsbc_ev_ind", "fcfsbc_ev")]:
        d = T.ic_diff(pun, a, b)
        OUT[(q, f"diff {a} - {b}", per, "punished")] = d
        T.ev.log_variant(q, RC.variant_suffix() + f"diff {a} - {b} [punished]", per, d, agent=RC.AGENT)
        print(f"{per} diff {a} - {b}: {d}")
    # ---- Q3 Quality
    q = "T3-Q3 quality"
    for c in ["q_gp_to_op_assets", "q_gp_to_assets", "neg_gm_stdev"]:
        run(p, c, q, c, per)
    p = T.add_pcts(p, ["q_gp_to_op_assets", "q_gp_to_assets", "neg_gm_stdev"])
    p["quality_main_stab"] = T.mean_avail(p, ["r_q_gp_to_op_assets", "r_neg_gm_stdev"], weights=[0.75, 0.25])
    p["quality_nm_stab"] = T.mean_avail(p, ["r_q_gp_to_assets", "r_neg_gm_stdev"], weights=[0.75, 0.25])
    for c in ["quality_main_stab", "quality_nm_stab"]:
        run(p, c, q, c, per)
    pun = p[p.punished]
    for a, b in [("q_gp_to_op_assets", "q_gp_to_assets"), ("quality_main_stab", "q_gp_to_op_assets")]:
        d = T.ic_diff(pun, a, b)
        OUT[(q, f"diff {a} - {b}", per, "punished")] = d
        T.ev.log_variant(q, RC.variant_suffix() + f"diff {a} - {b} [punished]", per, d, agent=RC.AGENT)
        print(f"{per} diff {a} - {b}: {d}")
    # ---- Q4 Dilution
    q = "T3-Q4 dilution"
    for c in ["neg_d_dil_3y_pa", "neg_d_dil_1y", "neg_d_dil_latest_q_yoy"]:
        run(p, c, q, c, per)
    for a, b in [("neg_d_dil_1y", "neg_d_dil_3y_pa"), ("neg_d_dil_latest_q_yoy", "neg_d_dil_3y_pa")]:
        d = T.ic_diff(pun, a, b)
        OUT[(q, f"diff {a} - {b}", per, "punished")] = d
        T.ev.log_variant(q, RC.variant_suffix() + f"diff {a} - {b} [punished]", per, d, agent=RC.AGENT)
        print(f"{per} diff {a} - {b}: {d}")
    # coverage within punished
    cols = T.INTACT_CHANGE + T.INTACT_LEVEL + ["ebit_ev", "fcfsbc_ev", "cheap_evgp", "cheap_B", "q_gp_to_op_assets",
                                              "neg_gm_stdev", "neg_d_dil_3y_pa", "neg_d_dil_1y", "neg_d_dil_latest_q_yoy"]
    print(per, "coverage punished:", p[p.punished][cols].notna().mean().round(2).to_dict())

with open("/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t3_parts_" + RC.TAG + ".json", "w") as f:
    json.dump({" | ".join(k): v for k, v in OUT.items()}, f, default=str, indent=0)
