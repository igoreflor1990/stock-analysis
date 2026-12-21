"""T3 Q5–Q6: component scores, overlap, combined weight sets (walk-forward), missing-data treatment."""
import itertools
import json

import numpy as np
import pandas as pd

import R3a_T3_common as T
import R3a_common as RC

C = T.COMP
SHORT = {c: c[2:] for c in C}
W = {
    "W1 equal 5": {c: 1 for c in C},
    "W2 illustrative renorm (P10 I20 C25 Q10 D10)": {"S_punished": 10, "S_intact": 20, "S_cheap": 25, "S_quality": 10, "S_dilution": 10},
    "W3 equal 4 (no Punished)": {"S_punished": 0, "S_intact": 1, "S_cheap": 1, "S_quality": 1, "S_dilution": 1},
    "W5 Cheap+Quality": {"S_punished": 0, "S_intact": 0, "S_cheap": 1, "S_quality": 1, "S_dilution": 0},
}


def combine(p, w, neutral=False):
    s = p[C].copy()
    if neutral:
        s = s.fillna(0.5)
    wt = pd.Series(w, dtype=float).reindex(C).fillna(0)
    num = (s * wt).sum(axis=1, min_count=1)
    den = s.notna().mul(wt).sum(axis=1)
    return (num / den).where(den > 0)


def knife(d, sig, outcome="x_12m"):
    """Share of top-quintile picks losing > 30% vs SPY, and of the whole set."""
    d = d.dropna(subset=[sig, outcome])
    top = d.groupby("month")[sig].transform(lambda s: s.rank(pct=True) > 0.8)
    return {"top_q_lose30": round(float((d[top][outcome] < -0.3).mean()), 3),
            "all_lose30": round(float((d[outcome] < -0.3).mean()), 3)}


OUT = {}
SKIP_DEV_COMPONENT_LOG = False
dev_ic = {}
for per in ["dev", "val"]:
    p = T.components(T.prepare(per))
    pn = T.components(T.prepare(per), neutral=True)
    pun = p[p.punished]
    print(f"\n===== {per}: punished rows {len(pun)}; component coverage:",
          pun[C].notna().mean().round(2).to_dict())
    q = "T3-Q5 components"
    for c in C:
        for s, d in [("punished", pun), ("all", p)]:
            for o in ["x_12m", "x_24m"]:
                r = T.evaluate_signal(d, c, q, f"{c} [{s}] {o}", per, outcome=o,
                                      log=not (per == "dev" and SKIP_DEV_COMPONENT_LOG))
                OUT[(q, c, per, s, o)] = r
                if o == "x_12m":
                    r.update(knife(d, c))
                print(f"{per} {s:8} {o} {c:11} {T.fmt(r)}" + (f" knife {knife(d, c)}" if o == "x_12m" and s == "punished" else ""))
        if per == "dev":
            dev_ic[c] = OUT[(q, c, per, "punished", "x_12m")]["mean_ic"]
    # overlap: average monthly Spearman correlation of component scores within punished
    corr = {}
    for a, b in itertools.combinations(C, 2):
        v = [g[a].rank().corr(g[b].rank()) for _, g in pun.dropna(subset=[a, b]).groupby("month") if len(g) >= 15]
        corr[f"{SHORT[a]}~{SHORT[b]}"] = round(float(np.mean(v)), 3)
    OUT[(q, "component correlations", per, "punished")] = corr
    T.ev.log_variant(q, "component score correlations [punished]", per, corr, agent=RC.AGENT)
    print(per, "component correlations (punished):", corr)
    # weight sets
    if per == "dev":
        w4 = {c: max(0.0, dev_ic[c]) for c in C}
        if sum(w4.values()) == 0:
            w4 = {c: 1 for c in C}
        W["W4 dev-IC-weighted"] = w4
        print("W4 weights (from dev IC):", {SHORT[k]: round(v / sum(w4.values()), 3) for k, v in w4.items()})
    q = "T3-Q5 combined weights"
    for name, w in W.items():
        p["combo"] = combine(p, w)
        pun = p[p.punished]
        for o in ["x_12m", "x_24m"]:
            r = T.evaluate_signal(pun, "combo", q, f"{name} [punished] {o}", per, outcome=o)
            if o == "x_12m":
                r.update(knife(pun, "combo"))
            OUT[(q, name, per, "punished", o)] = r
            print(f"{per} punished {o} {name:45} {T.fmt(r)}" + (f" knife {knife(pun, 'combo')}" if o == "x_12m" else ""))
    # Q6 missing data
    q = "T3-Q6 missing data"
    w2 = W["W2 illustrative renorm (P10 I20 C25 Q10 D10)"]
    p["M1"] = combine(p, w2)
    pn["M2"] = combine(pn, w2, neutral=True)
    p["M2"] = pn["M2"]
    complete = p[C].notna().all(axis=1)
    p["M3"] = p.M1.where(complete)
    p["intact_M2"] = pn.S_intact
    pun = p[p.punished]
    print(per, "complete-case share (punished):", round(float(complete[p.punished].mean()), 3))
    for v in ["M1", "M2", "M3"]:
        r = T.evaluate_signal(pun, v, q, f"W2 combined {v} [punished]", per)
        OUT[(q, v, per, "punished")] = r
        print(f"{per} punished W2 {v:5} {T.fmt(r)}")
    for v, col in [("intact M1 drop+renorm", "S_intact"), ("intact M2 neutral 0.5", "intact_M2")]:
        r = T.evaluate_signal(pun, col, q, f"{v} [punished]", per)
        OUT[(q, v, per, "punished")] = r
        print(f"{per} punished {v:25} {T.fmt(r)}")
    for a, b in [("M2", "M1"), ("intact_M2", "S_intact")]:
        d = T.ic_diff(pun, a, b)
        T.ev.log_variant(q, RC.variant_suffix() + f"diff {a} - {b} [punished]", per, d, agent=RC.AGENT)
        OUT[(q, f"diff {a}-{b}", per, "punished")] = d
        print(per, f"diff {a}-{b}", d)
    # M3 vs M1 on the same complete-case rows is identical by construction; compare rows dropped
    inc = pun[~complete.loc[pun.index]]
    print(per, "incomplete rows (punished):", len(inc), "mean x_12m incomplete", round(float(inc.x_12m.mean()), 3),
          "complete", round(float(pun[complete.loc[pun.index]].x_12m.mean()), 3))

with open("/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t3_combine_" + RC.TAG + ".json", "w") as f:
    json.dump({" | ".join(k): v for k, v in OUT.items()}, f, default=str, indent=0)
