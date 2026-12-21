"""R3a: (1) who the punished companies that stopped trading are, and how they did vs punished survivors;
(2) robustness of the headline T1/T3/T4 results to the bankruptcy/unexplained-exit penalty (0%, 30% default, 100%)
and to the sample (full panel vs survivors only on the same, cleaned panel — isolates the effect of adding delisted names).

No new variants of the measures: the same headline statistics as the round-1 tests, recomputed under each setting.
Hold-out never read (ev.load refuses it). One log line per (setting, period) with agent R3a.
"""
import json

import numpy as np
import pandas as pd

import R3a_common as RC
from pipeline import evaluate as ev
from pipeline.delisted_panel import BAD_EXITS
import R3a_T3_common as T
import R3a_T1_punished as T1
import R3a_T4_flags as T4

OUT = {}
SETTINGS = [("full_pen30", 0.30, False), ("full_pen0", 0.0, False), ("full_pen100", 1.0, False), ("surv_pen30", 0.30, True)]
T4_KEYS = ["1d capex heavy & (funded red or capex>rev growth)", "3a FCF-SBC<0 & dilution>5%/yr",
           "4a net debt>3xOCF or OCF<=0 & net debt>0", "4b net debt>5xOCF or OCF<=0 & net debt>0",
           "5a receivables gap top decile", "6a short history (too new or since listing)", "7a impairment>5% rev",
           "9a runway<1.5y (FCF<0)", "10 accruals top decile"]
W = {"W1 equal 5": {c: 1 for c in T.COMP},
     "W3 equal 4 (no Punished)": {"S_punished": 0, "S_intact": 1, "S_cheap": 1, "S_quality": 1, "S_dilution": 1}}


def combine(p, w):
    s = p[T.COMP]
    wt = pd.Series(w, dtype=float).reindex(T.COMP).fillna(0)
    num = (s * wt).sum(axis=1, min_count=1)
    den = s.notna().mul(wt).sum(axis=1)
    return (num / den).where(den > 0)


def tail(s):
    s = s.dropna()
    return round(float((s < -0.3).mean()), 3) if len(s) else None


def r4(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


def composition(per):
    e = ev.eligible(ev.load(per))
    pun = e[e.excess_decline <= -0.25]
    d = pun[pun.delisted]
    names = d.drop_duplicates("symbol")
    out = {"eligible_rows": len(e), "eligible_delisted_rows": int(e.delisted.sum()),
           "eligible_delisted_names": int(e[e.delisted].symbol.nunique()),
           "punished_rows": len(pun), "punished_delisted_rows": len(d), "punished_delisted_names": len(names),
           "punished_delisted_share_rows": round(len(d) / len(pun), 3),
           "punished_delisted_names_by_exit": names.exit_reason.value_counts().to_dict(),
           "punished_delisted_rows_by_exit": d.exit_reason.value_counts().to_dict(),
           "punished_rows_window_ends_in_exit_12m": int(pun.fwd_12m_ended.fillna(False).astype(bool).sum())}
    # outcome: punished delisted vs punished survivors (within month)
    for o in ["x_12m", "x_24m"]:
        out[f"delisted_vs_survivor_{o}"] = ev.group_outcome(pun, pun.delisted, o)
    out["survivor_median_x12"] = r4(pun[~pun.delisted].x_12m.median())
    out["survivor_tail_x12"] = tail(pun[~pun.delisted].x_12m)
    grp = np.where(pun.exit_reason.isin(BAD_EXITS), "bad exit (bankruptcy/unexplained)",
                   np.where(pun.exit_reason.isin(["acquired", "taken private"]), "acquired / taken private", "survivor"))
    by = {}
    for g in ["acquired / taken private", "bad exit (bankruptcy/unexplained)", "survivor"]:
        s = pun[grp == g]
        by[g] = {"rows": len(s), "names": int(s.symbol.nunique()), "mean_x12_pooled": r4(s.x_12m.mean()),
                 "median_x12": r4(s.x_12m.median()), "lose30_x12": tail(s.x_12m),
                 "rows_window_ends_in_exit": int(s.fwd_12m_ended.fillna(False).astype(bool).sum())}
        ended = s[s.fwd_12m_ended.fillna(False).astype(bool)]
        by[g]["ended_rows_mean_x12"] = r4(ended.x_12m.mean()) if len(ended) else None
        by[g]["ended_rows_median_x12"] = r4(ended.x_12m.median()) if len(ended) else None
    out["by_group"] = by
    # same comparison for the whole eligible universe
    out["eligible_delisted_vs_survivor_x12"] = ev.group_outcome(e, e.delisted, "x_12m")
    return out


def t1_headline(per, pen, surv):
    e = RC.reprice(T1.prep(per), pen)
    if surv:
        e = e[~e.delisted]
    pun = e.excess_decline <= -0.25
    g = T1.gate(e, pun)
    ic_all = ev.ic(e, "P_a_excess_blume")
    ic_p = ev.ic(e[pun], "P_a_excess_blume")
    sp = ev.spread(e, "P_a_excess_blume", q=10)
    e["_dec"] = e.groupby("month").P_a_excess_blume.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
    d10 = e[e._dec == 9].x_12m
    speed = ev.ic(e[pun], "P_6b_speed")
    near = ev.ic(e, "P_g_near_low")
    return {"gate_names_per_month": g["names_per_month"], "gate_mean": g["mean_in"], "gate_median": g["median_in"],
            "gate_lose30": g["share_in_lose_30pct"], "gate_diff_vs_rest": g["diff"], "gate_diff_t": g["diff_t_yearly"],
            "ic_all": ic_all["mean_ic"], "ic_all_t": ic_all["t_yearly"], "ic_in_punished": ic_p["mean_ic"],
            "ic_in_punished_t": ic_p["t_yearly"], "D1_D10_mean": [sp["quintile_mean"][0], sp["quintile_mean"][-1]],
            "D10_lose30": tail(d10), "speed_ic_in_punished": speed["mean_ic"], "speed_t": speed["t_yearly"],
            "near_low_ic_all": near["mean_ic"]}


def t3_headline(per, pen, surv, w4):
    p = RC.reprice(T.prepare(per), pen)
    if surv:
        p = p[~p.delisted].copy()
    p = T.components(p)
    pun = p[p.punished]
    out = {}
    for c in T.COMP:
        r = ev.ic(pun, c)
        d = pun.dropna(subset=[c, "x_12m"])
        top = d.groupby("month")[c].transform(lambda s: s.rank(pct=True) > 0.8)
        out[c] = {"ic": r["mean_ic"], "t": r["t_yearly"], "q5_q1": ev.spread(pun, c).get("top_minus_bottom"),
                  "top_fifth_lose30": tail(d[top].x_12m)}
    ws = dict(W)
    if w4:
        ws["W4 dev-IC-weighted (weights from main run)"] = w4
    for name, w in ws.items():
        p["combo"] = combine(p, w)
        pun = p[p.punished]
        r = ev.ic(pun, "combo")
        d = pun.dropna(subset=["combo", "x_12m"])
        top = d.groupby("month").combo.transform(lambda s: s.rank(pct=True) > 0.8)
        out[name] = {"ic": r["mean_ic"], "t": r["t_yearly"], "q5_q1": ev.spread(pun, "combo").get("top_minus_bottom"),
                     "top_fifth_lose30": tail(d[top].x_12m)}
    out["all_punished_lose30"] = tail(pun.x_12m)
    return out


def t4_headline(feat, per, pen, surv):
    lo, hi = ev.PERIODS[per]
    t = RC.reprice(feat, pen)
    t = t[(t.excess_decline <= -0.25) & (t.month >= lo) & (t.month <= hi)]
    if surv:
        t = t[~t.delisted]
    t = t.reset_index(drop=True)
    F = T4.flags(t)
    out = {}
    for k in T4_KEYS:
        r = T4.evaluate_flag(t, F[k])["x_12m"]
        out[k] = {"share": round(float(F[k].fillna(False).mean()), 3), "tail_gap": r["monthly_tail_gap"],
                  "tail_gap_t": r["t_tail_gap"], "median_gap": r["monthly_median_gap"], "mean_gap": r["diff"],
                  "mean_gap_t": r["t_yearly"]}
    return out


if __name__ == "__main__":
    for per in ["dev", "val"]:
        OUT[f"composition_{per}"] = composition(per)
        ev.log_variant("R3a delisted composition (punished eligible)", "delisted vs survivors, by exit reason", per,
                       OUT[f"composition_{per}"], agent=RC.AGENT)
    w4 = json.load(open(f"{RC.SCR}/r3a_w4.json")) if __import__("os").path.exists(f"{RC.SCR}/r3a_w4.json") else None
    feat = T4.features()
    for name, pen, surv in SETTINGS:
        for per in ["dev", "val"]:
            r = {"T1": t1_headline(per, pen, surv), "T3": t3_headline(per, pen, surv, w4),
                 "T4": t4_headline(feat, per, pen, surv)}
            OUT[f"{name}_{per}"] = r
            ev.log_variant("R3a robustness: exit penalty and sample", name, per, r, agent=RC.AGENT)
            print(name, per, "done")
    with open(f"{RC.SCR}/r3a_robust.json", "w") as f:
        json.dump(OUT, f, default=str, indent=1)
    print("saved")
