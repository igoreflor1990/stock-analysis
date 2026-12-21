"""RT-stats attack 1c (dev only): search-adjusted test on EXCESS (not t). For each of the 219 team rules the null
distribution of its excess is built from 3000 run-preserving permutations; each rule's excess is standardised by its
own null mean and sd (z); per draw the max z over the 219 rules is taken; a candidate's adjusted p = share of draws
whose max z >= the candidate's observed z. Two nulls: N0 cells (month, size) [nothing kept], N2 cells
(month, size, punished, dilution <= 2%) [the BASE effect kept, so z measures the refinement beyond BASE-type cells].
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
cells = {"N0 (month,size)": code(d.month, sz), "N2 (month,size,punished,dil<=2%)": code(d.month, sz, d.P, d.lowdil),
         "N4 (month,size,punished,dil<=2%,cyclical industry)": code(d.month, sz, d.P, d.lowdil, d.cyc)}
import sys  # noqa: E402
if len(sys.argv) > 1:
    cells = {k: v for k, v in cells.items() if k.startswith(sys.argv[1])}
keys = rk + CANDS
obs = np.array([F.stats(y0, k)[0] for k in keys])
out = {}
for name, cell in cells.items():
    rng = np.random.default_rng(99)
    E = np.empty((3000, len(keys)))
    for i in range(3000):
        y = shuffle_cells(y0, cell, rng)
        E[i] = [F.stats(y, k)[0] for k in keys]
    mu, sd = np.nanmean(E, 0), np.nanstd(E, 0)
    Z = (E - mu) / sd
    zobs = (obs - mu) / sd
    nr = len(rk)
    zmax = np.nanmax(Z[:, :nr], axis=1)
    best = int(np.nanargmax(zobs[:nr]))
    res = {"best observed z among 219": round(float(zobs[best]), 2),
           "best rule": pd.read_pickle(c.T / "RT1_rules.pkl")[best]["rule"],
           "p(max z of 219 >= best observed)": float((zmax >= zobs[best]).mean()),
           "null max-z quantiles": {q: round(float(np.quantile(zmax, q)), 2) for q in [0.5, 0.9, 0.95]}}
    for j, k in enumerate(CANDS):
        jj = nr + j
        res[k] = {"excess": round(float(obs[jj]), 4), "null_mean": round(float(mu[jj]), 4), "z": round(float(zobs[jj]), 2),
                  "p_single": float((E[:, jj] >= obs[jj]).mean()), "p_adj_maxz_219": float((zmax >= zobs[jj]).mean())}
    out[name] = res
    print(name, json.dumps(res, indent=1), flush=True)
f = c.T / "RT1_null3.json"
prev = json.loads(f.read_text()) if f.exists() else {}
prev.update(out)
f.write_text(json.dumps(prev, indent=1))
