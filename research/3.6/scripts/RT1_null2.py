"""RT-stats attack 1b/2b (dev 2012-2021 only):
(a) Conditional search-adjusted nulls: the same run-preserving company-label permutation as RT1_null.py, but only
    within cells (month, size, punished) [N1] and (month, size, punished, dilution <= 2%) [N2]. N2 keeps the BASE
    effect (punished, low-dilution large caps) intact, so its max-t asks: given BASE, is any team refinement beyond
    the best-of-219 chance level?
(b) Industry null [N3]: permutation within (month, size, industry): keeps all industry timing; single-rule p.
(c) Company-cluster bootstrap (resample companies with replacement, 2000 draws) of the candidates' excess.
(d) Industry-matched incremental test: candidate event minus the mean of BASE rows that are NOT flagged by the
    candidate, same month, size and industry (no self-inclusion), next to the raw excess on the same events.
"""
import json

import numpy as np
import pandas as pd

import RT1_common as c

d = c.load("dev")
M = c.masks(d)
keypos = pd.Series(np.arange(len(d)), index=pd.MultiIndex.from_arrays([d.symbol.values, d.month.values]))
rules = pd.read_pickle(c.T / "RT1_rules.pkl")
sets = {}
for i, r in enumerate(rules):
    sets[f"R{i:03d}"] = (keypos.reindex(pd.MultiIndex.from_tuples(r["keys"])).dropna().astype(int).values
                         if r["keys"] else np.array([], int))
CANDS = ["BASE", "A42", "A53", "A49", "C24", "C25", "B53", "B39"]
for k in CANDS:
    sets[k] = np.flatnonzero(M[k].fillna(False).values)
F = c.Fast(d, sets)
rk = [k for k in sets if k.startswith("R")]
y0 = d.rel_x_12m.values.astype(float)
sym_code, syms = pd.factorize(d.symbol)


def shuffle_cells(y, cell, rng):
    u = rng.random(len(syms))[sym_code]
    order = np.lexsort((u, cell))
    cs = cell[order]
    start = np.r_[True, cs[1:] != cs[:-1]]
    gid = np.cumsum(start) - 1
    gstart = np.flatnonzero(start)
    gend = np.r_[gstart[1:], len(order)]
    nxt = np.arange(len(order)) + 1
    last = nxt == gend[gid]
    nxt[last] = gstart[gid[last]]
    out = y.copy()
    out[order] = y[order[nxt]]
    return out


def code(*cols):
    return pd.factorize(pd.Series(list(zip(*[np.asarray(x) for x in cols]))))[0].astype(np.int64)


sz = d["size"].astype(str).values
cells = {"N1 (month,size,punished)": code(d.month, sz, d.P),
         "N2 (month,size,punished,dil<=2%)": code(d.month, sz, d.P, d.lowdil),
         "N3 (month,size,industry)": code(d.month, sz, d.industry.fillna("?"))}
obs = {k: F.stats(y0, k) for k in sets}
obs_t = np.array([np.nan_to_num(obs[k][1], nan=-9) for k in rk])
res = {"observed_best_t_219": float(obs_t.max())}
rng = np.random.default_rng(2024)
for name, cell in cells.items():
    mx, own = [], {k: [] for k in CANDS}
    for _ in range(2000):
        y = shuffle_cells(y0, cell, rng)
        mx.append(max(np.nan_to_num(F.stats(y, k)[1], nan=-9) for k in rk))
        for k in CANDS:
            st = F.stats(y, k)
            own[k].append((st[0], st[1]))
    mx = np.array(mx)
    out = {"null max-t quantiles": {q: round(float(np.quantile(mx, q)), 2) for q in [0.5, 0.9, 0.95]},
           "p(best of 219 >= observed best)": float((mx >= obs_t.max()).mean())}
    for k in CANDS:
        a = np.array(own[k])
        out[k] = {"obs_ex": round(obs[k][0], 4), "obs_t": round(obs[k][1], 2),
                  "null_mean_ex": round(float(np.nanmean(a[:, 0])), 4),
                  "p_single_ex": float((a[:, 0] >= obs[k][0]).mean()),
                  "p_single_t": float((np.nan_to_num(a[:, 1], nan=-9) >= obs[k][1]).mean()),
                  "p_maxT_219": float((mx >= obs[k][1]).mean())}
    res[name] = out
    print(name, json.dumps(out), flush=True)

# (c) company-cluster bootstrap
boot = {}
rng = np.random.default_rng(5)
for k in CANDS:
    s = d.loc[M[k].fillna(False)].dropna(subset=["rel_x_12m"])[["symbol", "month", "rel_x_12m"]]
    names = s.symbol.unique()
    g = {n: s[s.symbol == n] for n in names}
    ex = []
    for _ in range(2000):
        pick = rng.choice(names, len(names), replace=True)
        b = pd.concat([g[n] for n in pick])
        ex.append(b.groupby("month").rel_x_12m.mean().mean())
    ex = np.array(ex)
    boot[k] = {"excess": round(float(s.groupby("month").rel_x_12m.mean().mean()), 4),
               "p5": round(float(np.quantile(ex, 0.05)), 4), "p50": round(float(np.median(ex)), 4),
               "share_draws_le_0": round(float((ex <= 0).mean()), 4)}
    print("cluster bootstrap", k, boot[k], flush=True)
res["company_cluster_bootstrap"] = boot

# (d) industry-matched incremental vs BASE rows not flagged by the candidate
base_s = d.P & (d.d_dil_1y <= 0.02)
inc = {}
for k in ["A42", "A53", "A49", "C24", "C25", "B53", "B39"]:
    m = M[k].fillna(False)
    ref = base_s & ~m
    rm = d[ref].groupby(["month", "size", "industry"], observed=True).rel_x_12m.agg(["mean", "count"])
    s = d[m].join(rm, on=["month", "size", "industry"]).dropna(subset=["rel_x_12m", "mean"])
    s["diff"] = s.rel_x_12m - s["mean"]
    coh = s.groupby("month")["diff"].mean()
    t, y = c.yearly_t(coh)
    raw = s.groupby("month").rel_x_12m.mean()
    traw, _ = c.yearly_t(raw)
    inc[k] = {"events_with_industry_ref": int(len(s)), "of": int(m.sum()), "names": int(s.symbol.nunique()),
              "diff_vs_BASE_same_industry": round(float(coh.mean()), 4), "t": round(t, 2),
              "yrs_pos": f"{int((y > 0).sum())}/{len(y)}", "share_events_beat": round(float((s["diff"] > 0).mean()), 3),
              "raw_excess_same_events": round(float(raw.mean()), 4), "raw_t": round(traw, 2)}
    print("industry-matched", k, inc[k], flush=True)
res["industry_matched_vs_BASE_complement"] = inc
(c.T / "RT1_null2.json").write_text(json.dumps(res, indent=1, default=str))
