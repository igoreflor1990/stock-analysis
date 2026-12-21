"""RT-stats attack 1: search-adjusted significance (dev 2012-2021 only).

Null: company-label permutation within (month, size) cells with a key fixed per company per draw (RT1_common.
shuffle_outcome), so each rule keeps its exact flagged rows, episode structure, names and concentration, but the
link between a company's flags and its own later returns is broken. All 219 logged team rules (rebuilt exactly by
RT1_capture.py) are scored on the SAME permuted outcomes in each draw, so the max over rules carries the real
correlation between the teams' tries (Westfall-Young max-t).

Reported per draw: max yearly t over the 219 rules (and per team), max excess among rules with >= 30 names and top
name <= 10%, whether any rule passes the full promotion bar, and the candidates' own statistics (event and episode
level). p-values: share of draws >= observed.
"""
import json
import sys
import time

import numpy as np
import pandas as pd

import RT1_common as c

N_DRAWS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
d = c.load("dev")
M = c.masks(d)
keypos = pd.Series(np.arange(len(d)), index=pd.MultiIndex.from_arrays([d.symbol.values, d.month.values]))
rules = pd.read_pickle(c.T / "RT1_rules.pkl")
sets, meta = {}, {}
for i, r in enumerate(rules):
    k = f"R{i:03d}"
    pos = keypos.reindex(pd.MultiIndex.from_tuples(r["keys"])).dropna().astype(int).values if r["keys"] else np.array([], int)
    sets[k] = np.sort(pos)
    names = d.symbol.values[pos]
    vc = pd.Series(names).value_counts()
    meta[k] = {"agent": r["agent"], "rule": r["rule"], "n_names": int(vc.size),
               "top_share": float(vc.iloc[0] / len(pos)) if len(pos) else 1.0}
CANDS = ["BASE", "A42", "A53", "A49", "C24", "C25", "B53", "B39"]
for k in CANDS:
    sets[k] = np.flatnonzero(M[k].fillna(False).values)
F = c.Fast(d, sets)
y0 = d.rel_x_12m.values.astype(float)
rule_keys = [k for k in sets if k.startswith("R")]
eligible_prom = np.array([meta[k]["n_names"] >= 30 and meta[k]["top_share"] <= 0.10 for k in rule_keys])
agents = np.array([meta[k]["agent"] for k in rule_keys])

# episode codes for candidate rows (episode-level statistics)
epi = {k: c.episodes(d, M[k]).values[sets[k]].astype(int) for k in CANDS}


def episode_stat(y, k):
    yy = y[sets[k]]
    ok = ~np.isnan(yy)
    e = epi[k][ok]
    codes, inv = np.unique(e, return_inverse=True)
    em = np.bincount(inv, weights=yy[ok]) / np.bincount(inv)
    return em.mean(), (em > 0).mean(), len(em)


def all_stats(y):
    res = np.array([F.stats(y, k) for k in rule_keys])   # excess, t, precision, years+ share
    ex, t, pr, yp = res.T
    t = np.nan_to_num(t, nan=-9)
    prom = (ex >= 0.05) & (t >= 2.5) & (yp >= 0.7) & (pr >= 0.55) & eligible_prom
    out = {"max_t": t.max(), "max_ex_elig": np.nanmax(np.where(eligible_prom, ex, np.nan)),
           "max_t_elig": t[eligible_prom].max(), "n_prom": int(prom.sum())}
    for a in np.unique(agents):
        out[f"max_t_{a}"] = t[agents == a].max()
    for k in CANDS:
        e, tt, p, _ = F.stats(y, k)
        out[f"{k}_ex"], out[f"{k}_t"], out[f"{k}_prec"] = e, tt, p
        em, ep, _ = episode_stat(y, k)
        out[f"{k}_epi"], out[f"{k}_epi_pos"] = em, ep
    return out, res


obs, obs_res = all_stats(y0)
best = int(np.argmax(np.nan_to_num(obs_res[:, 1], nan=-9)))
print("observed:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in obs.items()})
print("best-t rule:", meta[rule_keys[best]], obs_res[best])
prom_rules = [meta[rule_keys[i]]["rule"] for i in range(len(rule_keys))
              if obs_res[i, 0] >= 0.05 and obs_res[i, 1] >= 2.5 and obs_res[i, 3] >= 0.7 and obs_res[i, 2] >= 0.55
              and eligible_prom[i]]
print("rules passing promotion on dev:", len(prom_rules), prom_rules)

# run-structure check of the permutation: share of a company's consecutive flagged months that keep the same donor
rng = np.random.default_rng(12345)
t0 = time.time()
draws = []
for i in range(N_DRAWS):
    y = c.shuffle_outcome(d, y0, rng)
    o, _ = all_stats(y)
    draws.append(o)
    if i == 4:
        print(f"~{(time.time() - t0) / 5 * N_DRAWS / 60:.1f} min for {N_DRAWS} draws", flush=True)
D = pd.DataFrame(draws)
D.to_pickle(c.T / "RT1_null_draws.pkl")

summary = {"n_draws": N_DRAWS, "n_rules": len(rule_keys), "observed": {k: float(v) for k, v in obs.items()},
           "best_rule": meta[rule_keys[best]]["rule"], "promoted_rules_dev": prom_rules}
pv = {}
pv["max_t (best of 219) >= observed best"] = float((D.max_t >= obs["max_t"]).mean())
pv["max_t among promotable-size rules >= observed"] = float((D.max_t_elig >= obs["max_t_elig"]).mean())
pv["max excess among promotable-size rules >= observed"] = float((D.max_ex_elig >= obs["max_ex_elig"]).mean())
pv["n rules passing promotion >= observed"] = float((D.n_prom >= obs["n_prom"]).mean())
pv["any rule passes promotion by chance"] = float((D.n_prom >= 1).mean())
pv["null n_prom mean"] = float(D.n_prom.mean())
for a in np.unique(agents):
    pv[f"team {a}: max_t >= observed team max"] = float((D[f"max_t_{a}"] >= obs[f"max_t_{a}"]).mean())
for k in CANDS:
    pv[k] = {"obs_ex": round(obs[f"{k}_ex"], 4), "obs_t": round(obs[f"{k}_t"], 2),
             "p_single_ex": float((D[f"{k}_ex"] >= obs[f"{k}_ex"]).mean()),
             "p_single_t": float((D[f"{k}_t"].fillna(-9) >= obs[f"{k}_t"]).mean()),
             "p_maxT_219 (Westfall-Young)": float((D.max_t >= obs[f"{k}_t"]).mean()),
             "p_maxT_own_team": None,
             "obs_episode_mean": round(obs[f"{k}_epi"], 4), "obs_episode_pos": round(obs[f"{k}_epi_pos"], 3),
             "n_episodes": episode_stat(y0, k)[2],
             "p_episode_mean": float((D[f"{k}_epi"] >= obs[f"{k}_epi"]).mean()),
             "null_ex_95": round(float(D[f"{k}_ex"].quantile(0.95)), 4),
             "null_t_95": round(float(D[f"{k}_t"].quantile(0.95)), 2)}
team = {"A42": "T-news", "A53": "T-news", "A49": "T-news", "C24": "T-insider", "C25": "T-insider", "B53": "T-value",
        "B39": "T-value"}
for k, a in team.items():
    pv[k]["p_maxT_own_team"] = float((D[f"max_t_{a}"] >= obs[f"{k}_t"]).mean())
summary["p"] = pv
summary["null_quantiles"] = {col: {q: round(float(D[col].quantile(q)), 3) for q in [0.5, 0.9, 0.95, 0.99]}
                             for col in ["max_t", "max_t_elig", "max_ex_elig", "n_prom"]}
print(json.dumps(summary, indent=1, default=str))
(c.T / "RT1_null_summary.json").write_text(json.dumps(summary, indent=1, default=str))
