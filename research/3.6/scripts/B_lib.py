"""Team B helpers: harness frame + B features, run-and-log."""
import json

import numpy as np
import pandas as pd

from pipeline import evaluate as ev
from pipeline import harness as hz

FEAT = ev.H / "tournament" / "B_features.pkl"
RESULTS = ev.H / "tournament" / "B_results.jsonl"
AGENT = "T-value"


def load(period="dev"):
    d = hz.frame(period)
    f = pd.read_pickle(FEAT)
    keep = [c for c in f.columns if c not in ("symbol", "month", "industry")]
    d = d.drop(columns=[c for c in keep if c in d.columns]).join(f[keep])   # numeric versions from B_features
    # industry-relative and same-size relative EV/GP and FCF yield (eligible universe, that month)
    for c in ["l_evgp", "l_evs", "y_fcfsbc", "y_ebit"]:
        d[f"ind_{c}"] = d[c] - d.groupby(["month", "industry"])[c].transform("median")
        d[f"sz_{c}"] = d[c] - d.groupby(["month", "size"], observed=True)[c].transform("median")
    # growth-adjusted EV/GP residual (as T3 cheap_evgp): higher = cheaper vs growth
    d["cheap_evgp"] = np.nan
    d["slope_g"] = np.nan
    ok = d.l_evgp.notna() & d.i_rev_growth.notna()
    for m, g in d[ok].groupby("month"):
        x = g.i_rev_growth.clip(*g.i_rev_growth.quantile([0.01, 0.99]))
        b, a = np.polyfit(x, g.l_evgp, 1)
        d.loc[g.index, "cheap_evgp"] = -(g.l_evgp - (a + b * x))
        d.loc[d.month == m, "slope_g"] = b
    # growth change vs own history, and own-history discount adjusted for it (monthly cross-sectional slope)
    d["dg_own"] = d.i_rev_growth.clip(-1, 3) - d.med3_i_rev_growth
    d["dgm_own"] = d.i_gm_now - d.med3_i_gm_now
    d["oh3_adj"] = d.oh3_l_evgp - d.slope_g * d.dg_own.clip(-0.5, 0.5)
    d["large"] = d["size"] == "large"
    return d


def guard(d, rg=0.05, dgm=-0.02, dil=0.03):
    return (d.i_rev_growth >= rg) & (d.i_d_gm >= dgm) & (d.d_dil_3y_pa <= dil)


def pctm(d, col):
    return d.groupby("month")[col].rank(pct=True)


def run(d, rule_id, desc, mask, period="dev", log=True, show=True, **kw):
    r = hz.assess(d, mask, **kw)
    r24 = hz.assess(d, mask, outcome="x_24m", **kw)
    pc = hz.promotion_check(r) if period == "dev" else {}
    name = f"{rule_id}: {desc}"
    if log:
        hz.record(AGENT, name, period, r)
        with open(RESULTS, "a") as fh:
            fh.write(json.dumps({"rule": name, "period": period, "r12": r, "r24": r24, "promo": pc}, default=str) + "\n")
    if show:
        if not r.get("n_events"):
            print(f"{rule_id:5s} {period} no events  {desc}")
        else:
            print(f"{rule_id:5s} {period} ex {r['excess_vs_bench']:+.3f} med {r['median_event_vs_bench']:+.3f} "
                  f"prec {r['precision']:.2f} t {r['t_yearly']} yrs {r['years_positive']} names {r['n_names']} "
                  f"ev {r['n_events']} pm {r['per_month']} lose30 {r['lose30_vs_spy']:.2f}/{r['bench_lose30']:.2f} "
                  f"top {r['top_name']} {r['top_name_share']:.2f} L {r['large_share']:.2f} | 24m "
                  f"{r24.get('excess_vs_bench', float('nan')):+.3f} | {'PROMOTE' if pc.get('promote') else ''}  {desc}")
    return r, r24, pc


def entries(d, mask, cooldown=12):
    """Keep a flagged company-month only if the company was not flagged in the previous `cooldown`-1 months
    (first entry into the condition; repeats inside the window dropped). Point-in-time: uses earlier months only."""
    m = mask.reindex(d.index).fillna(False).astype(bool)
    out = pd.Series(False, index=d.index)
    for sym, g in d.loc[m, ["symbol", "month"]].sort_values("month").groupby("symbol"):
        last = None
        for idx, mo in zip(g.index, g.month):
            if last is None or (mo.year - last.year) * 12 + (mo.month - last.month) >= cooldown:
                out.at[idx] = True
                last = mo
    return out
