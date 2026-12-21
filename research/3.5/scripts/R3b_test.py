"""R3b (rerun of R2a on the full panel incl. delisted .DL names) tests: disconnect (Q1), fall attribution (Q2), interaction with Dilution (Q3). Variants pre-listed in
research/3.5/R2a_disconnect.md. Runs on dev and val only (evaluate.load refuses the hold-out)."""
import json
import sys

import numpy as np
import pandas as pd

from pipeline import evaluate as ev

DER = "/private/tmp/claude-501/s/807778857753/scratchpad/r3b_derived.pkl"
OUT = "/private/tmp/claude-501/s/807778857753/scratchpad/r3b_r2a_results.json"
AG = "R3b"
d = pd.read_pickle(DER)


def wpct(df, col):
    """Percentile rank within each month, within the tested (punished) set."""
    return df.groupby("month")[col].rank(pct=True)


def yearly_t(s: pd.Series):
    y = s.groupby(s.index.year).mean()
    t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
    return y, (round(float(t), 2) if pd.notna(t) else None)


def build(period):
    p = ev.eligible(ev.load(period))
    p = p[p.excess_decline <= -0.25].copy()
    p = p.merge(d.drop(columns=[c for c in d.columns if c.startswith(("pk_", "nw_"))]), on=["symbol", "month"], how="left")
    p["fall"] = -p.excess_decline
    g1 = 1 + p.d_gp
    p["V1_gp_disc"] = np.where(g1 > 0, 1 - (1 + p.ret_from_high) / g1, np.nan)
    p["V2_rev_disc"] = np.where(1 + p.d_rev > 0, 1 - (1 + p.ret_from_high) / (1 + p.d_rev), np.nan)
    parts = []
    for c in ["d_rev", "d_gp", "d_om", "d_fcf"]:
        p["r_" + c] = wpct(p, c)
        parts.append("r_" + c)
    p["F"] = p[parts].mean(axis=1)  # mean of available parts
    p["r_fall"] = wpct(p, "fall")
    p["V3_rank_disc"] = p.r_fall - (1 - p.F)
    p["V4_F"] = p.F
    p["V5_improved"] = ((p.new_period == 1) & (p.d_rev > 0) & (p.d_gp > 0) & (p.d_om >= 0)).astype(float)
    p.loc[p.F.isna(), "V5_improved"] = np.nan
    p["V6_sector_share"] = -p.co_share
    p["V7_co_part"] = p.co_part
    p["V8_sectorwide"] = (p.co_share <= 0.5).astype(float).where(p.co_share.notna())
    p["dil"] = -p.d_dil_3y_pa.map(lambda x: pd.to_numeric(x, errors="coerce")).astype(float)
    for c in ["i_d_rev_growth", "i_d_gm", "i_d_om", "i_d_fcf_sbc_m"]:
        p["r_" + c] = wpct(p.assign(**{c: pd.to_numeric(p[c], errors="coerce")}), c)
    p["intact4"] = p[["r_i_d_rev_growth", "r_i_d_gm", "r_i_d_om", "r_i_d_fcf_sbc_m"]].mean(axis=1)  # T3-style YoY change
    return p


def tails(p, sig, outcome="x_12m"):
    """Pooled share losing > 30% vs SPY in the top and bottom fifth (within-month fifths)."""
    q = p.dropna(subset=[sig, outcome]).copy()
    q["b"] = q.groupby("month")[sig].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)
                                                if len(s) >= 15 else np.nan)
    q = q.dropna(subset=["b"])
    k = q.groupby("b")[outcome].apply(lambda s: (s < -0.30).mean())
    med = q.groupby("b")[outcome].median()
    return {"knife_bottom": round(float(k.iloc[0]), 3), "knife_top": round(float(k.iloc[-1]), 3),
            "median_bottom": round(float(med.iloc[0]), 3), "median_top": round(float(med.iloc[-1]), 3)}


def cont(p, sig, period, q, label, log=True):
    r = {}
    for oc in ["x_12m", "x_24m"]:
        i = ev.ic(p, sig, oc)
        s = ev.spread(p, sig, oc)
        r[oc] = {"mean_ic": i.get("mean_ic"), "t": i.get("t_yearly"), "pos_years": i.get("share_positive_years"),
                 "by_year": i.get("by_year"), "quintiles": s.get("quintile_mean"), "q5_q1": s.get("top_minus_bottom"),
                 "n": int(p[[sig, oc]].dropna().shape[0])}
    r["tails"] = tails(p, sig)
    if log:
        ev.log_variant(q, label, period, r, agent=AG)
    return r


def binary(p, col, period, q, label, log=True):
    b = p.dropna(subset=[col]).copy()
    m = b[col].astype(bool)
    r = {}
    for oc in ["x_12m", "x_24m"]:
        g = ev.group_outcome(b, m, oc)
        a = b[m].groupby("month")[oc].mean()
        o = b[~m].groupby("month")[oc].mean()
        diff = (a - o).dropna()
        y, t = yearly_t(diff) if len(diff) else (pd.Series(dtype=float), None)
        g["t"] = t
        g["by_year"] = {int(k): round(float(v), 3) for k, v in y.items()}
        g["share_in"] = round(float(m.mean()), 3)
        g["share_out_lose_30pct"] = round(float((b[~m][oc].dropna() < -0.3).mean()), 3)
        r[oc] = g
    if log:
        ev.log_variant(q, label, period, r, agent=AG)
    return r


def rank_reg(p, sig, other="dil", outcome="x_12m", min_n=15):
    """Monthly OLS of outcome percentile on centred percentiles of `other` and `sig` (within punished)."""
    rows = []
    for m, g in p.dropna(subset=[sig, other, outcome]).groupby("month"):
        if len(g) < min_n:
            continue
        X = np.column_stack([np.ones(len(g)), g[other].rank(pct=True) - 0.5, g[sig].rank(pct=True) - 0.5])
        y = g[outcome].rank(pct=True) - 0.5
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        rows.append((m, b[1], b[2]))
    s = pd.DataFrame(rows, columns=["m", "b_other", "b_sig"]).set_index("m")
    out = {"months": len(s)}
    for c in ["b_other", "b_sig"]:
        y, t = yearly_t(s[c])
        out[c] = round(float(s[c].mean()), 4)
        out[c + "_t"] = t
        out[c + "_by_year"] = {int(k): round(float(v), 3) for k, v in y.items()}
    return out


def ic_diff(p, a, b, outcome="x_12m", min_n=15):
    q = p.dropna(subset=[a, b, outcome])
    rows = []
    for m, g in q.groupby("month"):
        if len(g) >= min_n:
            rows.append((m, g[a].rank().corr(g[outcome].rank()) - g[b].rank().corr(g[outcome].rank())))
    s = pd.Series(dict(rows))
    y, t = yearly_t(s)
    return {"diff": round(float(s.mean()), 4), "t": t, "by_year": {int(k): round(float(v), 3) for k, v in y.items()},
            "months": len(s)}


def double_sort(p, sig, other="dil", outcome="x_12m", min_n=15):
    q = p.dropna(subset=[sig, other, outcome]).copy()
    cells = []
    for m, g in q.groupby("month"):
        if len(g) < min_n:
            continue
        a = pd.qcut(g[other].rank(method="first"), 3, labels=["D_lo", "D_mid", "D_hi"])
        b = pd.qcut(g[sig].rank(method="first"), 3, labels=["S_lo", "S_mid", "S_hi"])
        cells.append(g.groupby([a, b], observed=True)[outcome].mean().rename(m))
    t = pd.concat(cells, axis=1).mean(axis=1).unstack()
    return {k: {kk: round(float(vv), 4) for kk, vv in v.items()} for k, v in t.to_dict(orient="index").items()}


res = {}
for period in ["dev", "val"]:
    p = build(period)
    R = res[period] = {"n_rows": len(p), "months": int(p.month.nunique()),
                       "coverage": {c: round(float(p[c].notna().mean()), 3) for c in
                                    ["d_rev", "d_gp", "d_om", "d_fcf", "F", "co_part", "V1_gp_disc"]},
                       "new_period_share": round(float((p.new_period == 1).mean()), 3)}
    # descriptive attribution
    R["attrib_mean"] = {c: round(float(p[c].mean()), 3) for c in ["ret_from_high", "mkt_part", "ind_part", "co_part"]}
    R["attrib_median_share"] = round(float(p.co_share.median()), 3)
    R["share_sectorwide"] = round(float(p.V8_sectorwide.mean()), 3)
    # Q1
    for v in ["V1_gp_disc", "V2_rev_disc", "V3_rank_disc", "V4_F"]:
        R[v] = cont(p, v, period, "R3b R2a-rerun Q1 disconnect", v)
    R["V5_improved"] = binary(p, "V5_improved", period, "R3b R2a-rerun Q1 disconnect", "V5_improved")
    # Q2
    for v in ["V6_sector_share", "V7_co_part"]:
        R[v] = cont(p, v, period, "R3b R2a-rerun Q2 attribution", v)
    R["V8_sectorwide"] = binary(p, "V8_sectorwide", period, "R3b R2a-rerun Q2 attribution", "V8_sectorwide")
    # Q3
    R["dil_alone"] = cont(p, "dil", period, "R3b R2a-rerun Q3 reference", "dilution alone (reference)", log=False)
    for v, lab in [("V3_rank_disc", "V9"), ("V6_sector_share", "V10")]:
        R[lab] = rank_reg(p, v)
        ev.log_variant("R3b R2a-rerun Q3 interaction", f"{lab} rank regression dil + {v}", period, R[lab], agent=AG)
    for v, lab in [("V3_rank_disc", "V11"), ("V6_sector_share", "V12")]:
        p["combo"] = (wpct(p, "dil") + wpct(p, v)) / 2
        p["combo"] = p.combo.where(p.dil.notna() & p[v].notna())
        p["dil_c"] = p.dil.where(p.combo.notna())
        R[lab] = {"ic_combo": cont(p, "combo", period, "", "", log=False)["x_12m"],
                  "ic_diff_vs_dil": ic_diff(p, "combo", "dil_c"),
                  "double_sort": double_sort(p, v)}
        ev.log_variant("R3b R2a-rerun Q3 interaction", f"{lab} 50/50 dil + {v} vs dil", period,
                       {k: R[lab][k] for k in ["ic_combo", "ic_diff_vs_dil"]}, agent=AG)
    # robustness (shown, not counted as variants)
    rb = R["robust"] = {}
    sub = p[p.new_period == 1]
    for v in ["V1_gp_disc", "V3_rank_disc", "V4_F"]:
        i = ev.ic(sub, v)
        rb[f"{v}_newperiod_ic"] = (i.get("mean_ic"), i.get("t_yearly"))
    rb["fall_and_F_rankreg"] = rank_reg(p, "V4_F", other="fall")
    rb["fall_and_co_share_rankreg"] = rank_reg(p, "V6_sector_share", other="fall")
    cors = {}
    for v in ["V1_gp_disc", "V2_rev_disc", "V3_rank_disc", "V4_F", "V6_sector_share", "V7_co_part"]:
        cors[v] = {o: round(float(p.groupby("month").apply(lambda g: g[v].rank().corr(g[o].rank())).mean()), 3)
                   for o in ["fall", "dil", "intact4"]}
    rb["avg_monthly_spearman"] = cors
    ev.log_variant("R3b R2a-rerun robustness (not a variant)", "new-period subset, depth-controlled regressions", period,
                   {k: v for k, v in rb.items() if k != "avg_monthly_spearman"}, agent=AG)
    print(period, "rows", len(p))

json.dump(res, open(OUT, "w"), indent=1, default=str)
print(OUT)
