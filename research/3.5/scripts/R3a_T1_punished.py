"""R3a rerun of T1 on the full panel (survivors + companies that stopped trading); same pre-listed variants.
Switches (R3a_common): R3A_PENALTY, R3A_SAMPLE. Logging on unless R3A_LOG=0.

T1 (Punished): Q1–Q6 of the step 3.5 validation study. Pre-listed variants: research/3.5/T1_punished.md.

Uses evaluate.load('dev') / load('val') only (hold-out never read). Extra trailing measures come from T1_derive.py.
Every variant tried is logged with evaluate.log_variant(..., agent="T1").
Sign convention: each measure becomes a 'punishment score' where higher = more punished.
"""
import json
import sys

import numpy as np
import pandas as pd

import R3a_common as RC
from pipeline import evaluate as ev

DER = sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t1_derived.pkl"
OUT = sys.argv[2] if len(sys.argv) > 2 else f"/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t1_results_{RC.TAG}.json"
import os
LOG = os.environ.get("R3A_LOG", "1") == "1"
RES = {}


def prep(period):
    e = ev.eligible(ev.load(period)).copy()
    d = pd.read_pickle(DER)
    e = e.merge(d, on=["symbol", "month"], how="left")
    b = e.beta.fillna(1.0)
    e["beta_blume"] = b
    e["beta_raw"] = (b - 1 / 3) / (2 / 3)
    # punishment scores (higher = more punished)
    e["P_a_excess_blume"] = -e.excess_decline
    e["P_b_ret_from_high"] = -e.ret_from_high
    e["P_c_excess_beta1"] = -(e.ret_from_high - e.spy_since_high)
    e["P_d_rel_12m"] = -(e.ret_12m - e.spy_12m)
    e["P_e_rel_6m"] = -e.rel_6m
    e["P_f_excess_industry"] = -e.xs_ind
    e["P_g_near_low"] = -e.above_low
    e["P_raw_beta_excess"] = -(e.ret_from_high - e.beta_raw * e.spy_since_high)
    e["P_6a_days_since_high"] = e.days_since_high
    e["P_6b_speed"] = -e.excess_decline / (e.days_since_high.clip(lower=1) / 30.44)
    e["P_6c_vol_scaled"] = -e.excess_decline / e.vol_1y.replace(0, np.nan)
    return e


def yearly_t(s: pd.Series):
    s = s.dropna()
    y = s.groupby(s.index.year).mean()
    t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
    return round(float(s.mean()), 4), (round(float(t), 2) if pd.notna(t) else None), {int(k): round(float(v), 3) for k, v in y.items()}


def gate(e, mask, outcome="x_12m"):
    r = ev.group_outcome(e, mask, outcome)
    a = e[mask].groupby("month")[outcome].mean()
    b = e[~mask].groupby("month")[outcome].mean()
    diff = (a - b).dropna()
    _, t, by = yearly_t(diff)
    sel = e[mask]
    r.update({"names_per_month": round(float(sel.groupby("month").size().reindex(e.month.unique(), fill_value=0).mean()), 1),
              "diff_t_yearly": t, "diff_by_year": by,
              "share_in_beat_spy": round(float((sel[outcome] > 0).mean()), 3) if len(sel) else None,
              "mean_beta_in": round(float(sel.beta_blume.mean()), 3) if len(sel) else None})
    return r


def paired(e, mask_v, mask_d, outcome="x_12m"):
    """Variant gate minus default gate: monthly difference of in-group mean outcome; yearly t; share of months better."""
    a = e[mask_v].groupby("month")[outcome].mean()
    b = e[mask_d].groupby("month")[outcome].mean()
    d = (a - b).dropna()
    m, t, by = yearly_t(d)
    tail = (e[mask_v][outcome] < -0.3).mean() - (e[mask_d][outcome] < -0.3).mean()
    return {"mean_diff": m, "t_yearly": t, "by_year": by, "share_months_better": round(float((d > 0).mean()), 2),
            "tail_lose30_diff": round(float(tail), 3)}


def ic_diff(e, col, base="P_a_excess_blume", outcome="x_12m", min_n=15):
    rows = {}
    for m, g in e.dropna(subset=[col, base, outcome]).groupby("month"):
        if len(g) >= min_n:
            r = g[outcome].rank()
            rows[m] = g[col].rank().corr(r) - g[base].rank().corr(r)
    m, t, by = yearly_t(pd.Series(rows))
    return {"ic_minus_default": m, "t_yearly": t, "by_year": by}


def log(q, v, period, r):
    if LOG:
        ev.log_variant(q, v + RC.variant_suffix(), period, r, agent=RC.AGENT)


def measure_block(e, col, period, q, name, punished_mask):
    ic_all = ev.ic(e, col)
    sp = ev.spread(e, col)
    ic_p = ev.ic(e[punished_mask], col)
    top30 = e.groupby("month")[col].rank(pct=True) > 0.70
    g30 = gate(e, top30 & e[col].notna())
    r = {"ic_all": {k: ic_all.get(k) for k in ["months", "mean_ic", "t_yearly", "share_positive_years", "by_year"]},
         "quintiles": sp.get("quintile_mean"), "q5_minus_q1": sp.get("top_minus_bottom"),
         "q5_beats_q1_months": sp.get("top_beats_bottom_share_of_months"),
         "ic_within_punished": {k: ic_p.get(k) for k in ["months", "mean_ic", "t_yearly", "by_year"]},
         "gate_top30": {k: g30[k] for k in ["names_per_month", "mean_in", "median_in", "diff", "diff_t_yearly",
                                             "share_in_lose_30pct", "mean_beta_in", "diff_by_year"]}}
    log(q, name, period, r)
    return r


def run(period):
    e = prep(period)
    R = {}
    pun = e.excess_decline <= -0.25
    # ---------- Q1 ----------
    q1 = {}
    for h in ["x_6m", "x_12m", "x_24m"]:
        g = gate(e, pun, h)
        q1[h] = g
        log("Q1 base rate", f"default gate -25% vs rest, {h}", period, g)
    # by year detail for x_12m
    by = []
    for y, g in e.groupby(e.month.dt.year):
        m = g.excess_decline <= -0.25
        by.append({"year": int(y), "names_per_month": round(m.sum() / g.month.nunique(), 1),
                   "punished_x12": round(float(g[m].groupby("month").x_12m.mean().mean()), 3),
                   "rest_x12": round(float(g[~m].groupby("month").x_12m.mean().mean()), 3),
                   "punished_lose30": round(float((g[m].x_12m < -0.3).mean()), 3),
                   "rest_lose30": round(float((g[~m].x_12m < -0.3).mean()), 3)})
    q1["by_year"] = by
    dec = ev.spread(e, "P_a_excess_blume", q=10)
    q1["deciles_x12"] = dec
    dec24 = ev.spread(e, "P_a_excess_blume", "x_24m", q=10)
    q1["deciles_x24"] = dec24
    # decile left tail
    e["_dec"] = e.groupby("month").P_a_excess_blume.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
    q1["decile_lose30"] = e.groupby("_dec").x_12m.apply(lambda s: round(float((s < -0.3).mean()), 3)).tolist()
    q1["decile_median"] = e.groupby("_dec").x_12m.median().round(3).tolist()
    log("Q1 dose-response", "deciles of excess_decline (D10 = most punished)", period,
        {"x12": dec, "x24": dec24, "lose30": q1["decile_lose30"]})
    R["Q1"] = q1
    # ---------- Q2 ----------
    q2 = {}
    for col in ["P_a_excess_blume", "P_b_ret_from_high", "P_c_excess_beta1", "P_d_rel_12m", "P_e_rel_6m",
                "P_f_excess_industry", "P_g_near_low"]:
        q2[col] = measure_block(e, col, period, "Q2 measure", col, pun)
    R["Q2"] = q2
    # ---------- Q3 ----------
    q3 = {}
    for th in [-0.15, -0.20, -0.25, -0.30, -0.40]:
        g = gate(e, e.excess_decline <= th)
        q3[str(th)] = g
        log("Q3 gate threshold", f"excess_decline <= {th}", period, g)
    rel = e.groupby("month").excess_decline.rank(pct=True) <= 0.30
    q3["bottom30pct"] = gate(e, rel)
    log("Q3 gate threshold", "relative: bottom 30% of month by excess_decline", period, q3["bottom30pct"])
    R["Q3"] = q3
    # ---------- Q4 ----------
    rt = pun & (e.ret_12m > e.spy_12m)
    ep = e[pun]
    q4 = {"rt_share_of_punished": round(float(rt.sum() / pun.sum()), 3),
          "rt_vs_other_punished": ev.group_outcome(ep, rt[pun]),
          "rt_vs_other_punished_x24": ev.group_outcome(ep, rt[pun], "x_24m")}
    a = ep[rt[pun]].groupby("month").x_12m.mean()
    b = ep[~rt[pun]].groupby("month").x_12m.mean()
    q4["rt_minus_other_t"] = yearly_t((a - b).dropna())
    q4["keep_with_label"] = gate(e, pun)
    q4["exclude"] = gate(e, pun & ~rt)
    for k in ["rt_vs_other_punished", "keep_with_label", "exclude"]:
        log("Q4 round-trips", k, period, q4[k])
    R["Q4"] = q4
    # ---------- Q5 ----------
    chk = e[["beta_raw", "beta_raw_chk"]].dropna()
    q5 = {"raw_beta_backout_check": {"corr": round(float(chk.corr().iloc[0, 1]), 4),
                                     "median_abs_diff": round(float((chk.beta_raw - chk.beta_raw_chk).abs().median()), 4)}}
    for name, col in [("raw", "P_raw_beta_excess"), ("blume", "P_a_excess_blume"), ("beta1", "P_c_excess_beta1")]:
        mk = e[col] >= 0.25
        r = {"gate_-25": gate(e, mk), "ic_all": ev.ic(e, col)["mean_ic"], "ic_all_t": ev.ic(e, col)["t_yearly"],
             "ic_within_own_gate": ev.ic(e[mk], col)["mean_ic"]}
        q5[name] = r
        log("Q5 beta", f"{name} beta: gate -25% and IC", period, r)
    # overlap of selections
    sets = {n: set(map(tuple, e.loc[e[c] >= 0.25, ["symbol", "month"]].values)) for n, c in
            [("raw", "P_raw_beta_excess"), ("blume", "P_a_excess_blume"), ("beta1", "P_c_excess_beta1")]}
    q5["only_in_blume_not_beta1"] = gate(e, e.P_a_excess_blume.ge(0.25) & e.P_c_excess_beta1.lt(0.25))
    q5["only_in_beta1_not_blume"] = gate(e, e.P_c_excess_beta1.ge(0.25) & e.P_a_excess_blume.lt(0.25))
    q5["overlap_blume_beta1"] = round(len(sets["blume"] & sets["beta1"]) / len(sets["blume"] | sets["beta1"]), 3)
    q5["overlap_blume_raw"] = round(len(sets["blume"] & sets["raw"]) / len(sets["blume"] | sets["raw"]), 3)
    R["Q5"] = q5
    # ---------- Q6 ----------
    q6 = {}
    for col in ["P_6a_days_since_high", "P_6b_speed"]:
        icp = ev.ic(e[pun], col)
        spp = ev.spread(e[pun], col, min_n=15)
        r = {"ic_within_punished": {k: icp.get(k) for k in ["months", "mean_ic", "t_yearly", "by_year"]},
             "quintiles_within_punished": spp.get("quintile_mean"), "q5_minus_q1": spp.get("top_minus_bottom")}
        q6[col] = r
        log("Q6 extra", col + " within punished", period, r)
    q6["P_6c_vol_scaled"] = measure_block(e, "P_6c_vol_scaled", period, "Q6 extra", "P_6c_vol_scaled", pun)
    # 6a split: high within last 3 months vs older, among punished
    fresh = e.days_since_high <= 91
    q6["6a_fresh_vs_old_punished"] = ev.group_outcome(e[pun], fresh[pun])
    R["Q6"] = q6
    # ---------- paired comparisons vs the default ----------
    top = lambda c: (e.groupby("month")[c].rank(pct=True) > 0.70) & e[c].notna()
    PC = {"Q2_ic_vs_default": {}, "Q2_top30_vs_default_top30": {}, "Q3_vs_-25": {}}
    for col in ["P_b_ret_from_high", "P_c_excess_beta1", "P_d_rel_12m", "P_e_rel_6m", "P_f_excess_industry",
                "P_g_near_low", "P_6c_vol_scaled"]:
        PC["Q2_ic_vs_default"][col] = ic_diff(e, col)
        PC["Q2_top30_vs_default_top30"][col] = paired(e, top(col), top("P_a_excess_blume"))
        log("paired vs default", col + ": IC diff and top-30% gate diff", period,
            {"ic": PC["Q2_ic_vs_default"][col], "gate": PC["Q2_top30_vs_default_top30"][col]})
    for th in [-0.15, -0.20, -0.30, -0.40]:
        PC["Q3_vs_-25"][str(th)] = paired(e, e.excess_decline <= th, pun)
    PC["Q3_vs_-25"]["bottom30pct"] = paired(e, rel, pun)
    PC["Q4_exclude_vs_keep"] = paired(e, pun & ~rt, pun)
    PC["Q5_raw_vs_blume"] = paired(e, e.P_raw_beta_excess >= 0.25, pun)
    PC["Q5_beta1_vs_blume"] = paired(e, e.P_c_excess_beta1 >= 0.25, pun)
    log("paired vs default", "Q3/Q4/Q5 gate diffs", period, {k: v for k, v in PC.items() if not k.startswith("Q2")})
    R["paired"] = PC
    R["default_ic_by_year"] = ev.ic(e, "P_a_excess_blume")["by_year"]
    return R


if __name__ == "__main__":
    for per in ["dev", "val"]:
        RES[per] = run(per)
    with open(OUT, "w") as f:
        json.dump(RES, f, default=str, indent=1)
    print("saved", OUT)
