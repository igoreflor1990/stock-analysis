"""RT-stats attacks 2-4 on the candidates (dev 2012-2021; val 2022-2023 only for rules the teams already read there:
BASE (=A45), A42, A49, A53, C24, C25-slice).

PRE-LISTED combination rules (written before any of them was scored; logged as RT-stats):
  X1 two-of-three: punished & >= $10B & at least 2 of {EPS dip & dilution <= 2% (A42 condition);
     insider net $ buying 6m (C24 condition); market cap/GP >= 33% below own 3y median (B53 condition)}
  X2 A42 & market cap/GP own-3y discount <= -0.40
  X3 any-of-three (union) in punished >= $10B
  Val is read for X1-X3 only if they pass harness.promotion_check on dev.
"""
import json

import numpy as np
import pandas as pd

import RT1_common as c
from pipeline import harness as hz

OUT = {}
Q = "tournament-redteam"


def rec(name, period, r):
    hz.record(c.AGENT, name, period, r, question=Q)


def ev_stats(d, m, rel="rel_x_12m", outcome="x_12m"):
    m = m.reindex(d.index).fillna(False).astype(bool)
    s = d[m].dropna(subset=[rel])
    if s.empty:
        return {"n_events": 0}
    coh = s.groupby("month")[rel].mean()
    t, y = c.yearly_t(coh)
    names = s.symbol.value_counts()
    return {"n_events": int(len(s)), "n_names": int(names.size), "excess": round(float(coh.mean()), 4),
            "median": round(float(s[rel].median()), 4), "precision": round(float((s[rel] > 0).mean()), 3),
            "t": None if np.isnan(t) else round(t, 2), "yrs_pos": f"{int((y > 0).sum())}/{len(y)}",
            "top": f"{names.index[0]} {names.iloc[0] / len(s):.2f}",
            "lose30": round(float((s[outcome] < -0.30).mean()), 3) if outcome in s else None}


def fmt(r):
    if not r.get("n_events"):
        return "no events"
    return (f"ev {r['n_events']:4d} nm {r['n_names']:3d} ex {r['excess']:+.3f} med {r['median']:+.3f} "
            f"prec {r['precision']:.2f} t {r['t']} yrs {r['yrs_pos']} top {r['top']}")


def add_cols(d):
    # industry-adjusted outcome: vs other eligible companies, same month, size bucket and industry (>= 3 others)
    g = d.groupby(["month", "size", "industry"], observed=True)["x_12m"]
    sm, n = g.transform("sum"), g.transform("count")
    others = n - d.x_12m.notna().astype(int)
    d["rel_ind"] = np.where(others >= 3, d.x_12m - (sm - d.x_12m.fillna(0)) / others.replace(0, np.nan), np.nan)
    d["rel_cost"] = d.rel_x_12m - 0.005
    # cap single-stock outcome at +100% vs SPY (benchmark unchanged)
    d["rel_cap"] = d.x_12m.clip(upper=1.0) - d.bench_x_12m
    return d


def paired(d, m, ref, rel="rel_x_12m", by=("month", "size")):
    """Event outcome minus the mean outcome of `ref` rows in the same cell; monthly cohort mean; yearly t."""
    m = m.reindex(d.index).fillna(False).astype(bool)
    ref = ref.reindex(d.index).fillna(False).astype(bool)
    rm = d[ref].groupby(list(by), observed=True)[rel].mean().rename("refm")
    s = d[m].join(rm, on=list(by)).dropna(subset=[rel, "refm"])
    if s.empty:
        return {"n": 0}
    s["diff"] = s[rel] - s.refm
    coh = s.groupby("month")["diff"].mean()
    t, y = c.yearly_t(coh)
    return {"n": int(len(s)), "months": int(coh.size), "diff": round(float(coh.mean()), 4),
            "t": None if np.isnan(t) else round(t, 2), "yrs_pos": f"{int((y > 0).sum())}/{len(y)}",
            "share_events_beat_ref": round(float((s["diff"] > 0).mean()), 3)}


def within_perm(d, m, parent, n=2000, seed=7):
    """Permutation p for the candidate's excess when outcomes are shuffled only among parent rows (same month, size),
    keeping run structure. Tests whether the extra condition beats a random same-size pick from the parent."""
    y0 = d.rel_x_12m.values.astype(float)
    pos = np.flatnonzero(m.fillna(False).values)
    F = c.Fast(d, {"m": pos})
    obs = F.stats(y0, "m")[0]
    rng = np.random.default_rng(seed)
    w = parent.fillna(False).values
    null = np.array([F.stats(c.shuffle_outcome(d, y0, rng, within=w), "m")[0] for _ in range(n)])
    return {"obs": round(float(obs), 4), "null_mean": round(float(null.mean()), 4),
            "null_95": round(float(np.quantile(null, 0.95)), 4), "p": round(float((null >= obs).mean()), 4)}


def neighbours(d):
    P, L, dil, e, pg = d.excess_decline, d.mcap, d.d_dil_1y, d.eps_yoy, d.oh3_l_pgp
    nb = lambda W, k=1.0: (d[f"nb{W}"] >= 1) & (d[f"usd{W}"] > k * d[f"usd_s{W}"])
    return {
        "A42": {"gate -20%": (P <= -.20) & (L >= 1e10) & (dil <= .02) & (e < 0),
                "gate -30%": (P <= -.30) & (L >= 1e10) & (dil <= .02) & (e < 0),
                "floor $5B": (P <= -.25) & (L >= 5e9) & (dil <= .02) & (e < 0),
                "floor $20B": (P <= -.25) & (L >= 2e10) & (dil <= .02) & (e < 0),
                "dil <= 1%": (P <= -.25) & (L >= 1e10) & (dil <= .01) & (e < 0),
                "dil <= 3%": (P <= -.25) & (L >= 1e10) & (dil <= .03) & (e < 0),
                "EPS yoy < -5%": (P <= -.25) & (L >= 1e10) & (dil <= .02) & (e < -.05),
                "EPS yoy < +5%": (P <= -.25) & (L >= 1e10) & (dil <= .02) & (e < .05)},
        "C24": {"gate -20%": (P <= -.20) & nb(182), "gate -30%": (P <= -.30) & nb(182),
                "bought > 0.5x sold": (P <= -.25) & nb(182, .5), "bought > 2x sold": (P <= -.25) & nb(182, 2.),
                "window 91d": (P <= -.25) & nb(91), "window 365d": (P <= -.25) & nb(365)},
        "C25": {"gate -20%": (P <= -.20) & (L >= 1e10) & nb(182), "gate -30%": (P <= -.30) & (L >= 1e10) & nb(182),
                "floor $5B": (P <= -.25) & (L >= 5e9) & nb(182), "floor $20B": (P <= -.25) & (L >= 2e10) & nb(182),
                "bought > 0.5x sold": (P <= -.25) & (L >= 1e10) & nb(182, .5),
                "bought > 2x sold": (P <= -.25) & (L >= 1e10) & nb(182, 2.),
                "window 91d": (P <= -.25) & (L >= 1e10) & nb(91), "window 365d": (P <= -.25) & (L >= 1e10) & nb(365)},
        "B53": {"disc <= -0.30": (P <= -.25) & (L >= 1e10) & (pg <= -.30),
                "disc <= -0.50": (P <= -.25) & (L >= 1e10) & (pg <= -.50),
                "gate -20%": (P <= -.20) & (L >= 1e10) & (pg <= -.40), "gate -30%": (P <= -.30) & (L >= 1e10) & (pg <= -.40),
                "floor $5B": (P <= -.25) & (L >= 5e9) & (pg <= -.40), "floor $20B": (P <= -.25) & (L >= 2e10) & (pg <= -.40)},
        "BASE": {"gate -20%": (P <= -.20) & (L >= 1e10) & (dil <= .02), "gate -30%": (P <= -.30) & (L >= 1e10) & (dil <= .02),
                 "floor $5B": (P <= -.25) & (L >= 5e9) & (dil <= .02), "floor $20B": (P <= -.25) & (L >= 2e10) & (dil <= .02),
                 "dil <= 1%": (P <= -.25) & (L >= 1e10) & (dil <= .01), "dil <= 3%": (P <= -.25) & (L >= 1e10) & (dil <= .03)},
    }


def slices(d, m, k):
    out = {}
    m = m.fillna(False)
    yr = d.month.dt.year
    out["2012-16"] = ev_stats(d, m & (yr <= 2016))
    out["2017-21"] = ev_stats(d, m & (yr >= 2017))
    loo = {y: ev_stats(d, m & (yr != y)) for y in range(2012, 2022) if (m & (yr == y)).any()}
    out["leave-one-year-out min excess"] = min((v["excess"], y) for y, v in loo.items())
    out["leave-one-year-out min t"] = min(((v["t"] or -9), y) for y, v in loo.items())
    vc = d[m].symbol.value_counts()
    out["without top 3 names"] = ev_stats(d, m & ~d.symbol.isin(vc.index[:3]))
    out["without top 5 names"] = ev_stats(d, m & ~d.symbol.isin(vc.index[:5]))
    out["top 5 names"] = list(vc.index[:5])
    out["without delisted"] = ev_stats(d, m & ~d.delisted)
    out["entry month only (first of episode)"] = ev_stats(d, c.first_months(d, m))
    out["24 months"] = ev_stats(d, m, "rel_x_24m", "x_24m")
    out["after 0.5% round trip"] = ev_stats(d, m, "rel_cost")
    out["capped +100%"] = ev_stats(d, m, "rel_cap")
    out["industry-adjusted (same month, size, industry, >=3 peers)"] = ev_stats(d, m, "rel_ind")
    out["cyclical share"] = round(float(d[m].cyc.mean()), 3)
    out["cyclical part"] = ev_stats(d, m & d.cyc)
    out["non-cyclical part"] = ev_stats(d, m & ~d.cyc)
    return out


def main():
    d = add_cols(c.load("dev"))
    M = c.masks(d)
    P, L = d.P, d.L
    Acond = (d.eps_yoy < 0) & (d.d_dil_1y <= 0.02)
    Ccond = d.netbuy182
    Bcond = d.oh3_l_pgp <= -0.40
    cnt = Acond.astype(int) + Ccond.astype(int) + Bcond.fillna(False).astype(int)
    X = {"X1 two-of-three (A42 cond, insider net buy, P/GP disc) in punished >= $10B": P & L & (cnt >= 2),
         "X2 A42 & P/GP own-3y disc <= -0.40": M["A42"] & Bcond,
         "X3 any-of-three in punished >= $10B": P & L & (cnt >= 1)}

    # ---------- base table
    print("== dev: candidates (harness.assess)")
    for k in ["BASE", "BASE_f", "A42", "A53", "A49", "C24", "C25", "B53", "B39"]:
        r = hz.assess(d, M[k])
        rec(f"RT1 rerun {k}", "dev", r)
        OUT.setdefault("dev", {})[k] = {"r": ev_stats(d, M[k]), "promo": hz.promotion_check(r)["promote"]}
        print(f"{k:7s} {fmt(OUT['dev'][k]['r'])} promote={OUT['dev'][k]['promo']}")

    # ---------- attack 2: incremental value over BASE
    print("\n== attack 2: incremental value (dev)")
    base_s = P & (d.d_dil_1y <= 0.02)            # BASE generalised to every size bucket (for C24, which is all sizes)
    inc = {}
    parents = {"A42": M["BASE"], "A53": M["BASE"], "A49": P & L & (d.d_dil_1y <= 0.05), "C24": P, "C25": P & L,
               "B53": P & L, "B39": L}
    for k in ["A42", "A53", "A49", "C24", "C25", "B53", "B39", "BASE_f"]:
        m = M[k]
        r = {"vs BASE same month & size (paired)": paired(d, m, base_s),
             "vs BASE minus candidate (complement), same month & size": paired(d, m, base_s & ~m.fillna(False)),
             "vs own parent, same month & size": paired(d, m, parents.get(k, M["BASE"])),
             "vs BASE same month, size & cyclical/non-cyclical group": paired(d, m, base_s, by=("month", "size", "cyc")),
             "vs BASE same month, size & industry": paired(d, m, base_s, by=("month", "size", "industry"))}
        if k in parents:
            r["within-parent permutation (2000 draws, run-preserving)"] = within_perm(d, m, parents[k])
        inc[k] = r
        rec(f"RT1 incremental {k} vs BASE (paired)", "dev", {"n_events": r["vs BASE same month & size (paired)"]["n"], **r})
        print(k, json.dumps(r))
    # BASE + cyclical tilt: is A42 just that?
    tilt = {"BASE & cyclical": ev_stats(d, M["BASE"] & d.cyc), "BASE & non-cyclical": ev_stats(d, M["BASE"] & ~d.cyc),
            "A42 & cyclical": ev_stats(d, M["A42"] & d.cyc), "A42 & non-cyclical": ev_stats(d, M["A42"] & ~d.cyc),
            "BASE & cyclical & EPS up/missing": ev_stats(d, M["BASE"] & d.cyc & ~(d.eps_yoy < 0)),
            "BASE & non-cyc & EPS up/missing": ev_stats(d, M["BASE"] & ~d.cyc & ~(d.eps_yoy < 0)),
            "cyclical share BASE / A42 / B53 / C25": [round(float(d[M[k].fillna(False)].cyc.mean()), 3)
                                                      for k in ["BASE", "A42", "B53", "C25"]],
            "A42 vs BASE&cyclical (paired, same month)": paired(d, M["A42"], M["BASE"] & d.cyc, by=("month",))}
    for k, v in tilt.items():
        if isinstance(v, dict) and "n_events" in v:
            rec(f"RT1 tilt: {k}", "dev", v)
    inc["tilt"] = tilt
    print("tilt", json.dumps(tilt, default=str))
    OUT["incremental"] = inc

    # ---------- attack 3: stability
    print("\n== attack 3: stability (dev)")
    st = {}
    NB = neighbours(d)
    for k in ["A42", "C24", "C25", "B53", "BASE"]:
        st[k] = {"neighbours": {}, "slices": slices(d, M[k], k)}
        for nm, mm in NB[k].items():
            r = hz.assess(d, mm)
            rec(f"RT1 neighbour {k}: {nm}", "dev", r)
            st[k]["neighbours"][nm] = ev_stats(d, mm)
        print(k)
        for nm, v in st[k]["neighbours"].items():
            print(f"   nb {nm:22s} {fmt(v)}")
        for nm, v in st[k]["slices"].items():
            print(f"   sl {nm:40s} {fmt(v) if isinstance(v, dict) else v}")
        for nm, v in st[k]["slices"].items():
            if isinstance(v, dict) and v.get("n_events"):
                rec(f"RT1 slice {k}: {nm}", "dev", v)
    OUT["stability"] = st

    # ---------- attack 4: overlap and combinations
    print("\n== attack 4: overlap (dev, company-months / distinct names)")
    ov = {}
    sets = {k: set(zip(d[M[k].fillna(False)].symbol, d[M[k].fillna(False)].month)) for k in ["A42", "C25", "B53", "C24", "BASE"]}
    for a, b in [("A42", "C25"), ("A42", "B53"), ("B53", "C25"), ("A42", "C24")]:
        i = sets[a] & sets[b]
        ov[f"{a}&{b}"] = {"events": len(i), f"share of {a}": round(len(i) / len(sets[a]), 3),
                          f"share of {b}": round(len(i) / len(sets[b]), 3), "names": len({s for s, _ in i})}
    tri = sets["A42"] & sets["C25"] & sets["B53"]
    ov["all three"] = {"events": len(tri), "names": len({s for s, _ in tri})}
    ov["share of BASE events in A42/B53/C25"] = {k: round(len(sets[k] & sets["BASE"]) / len(sets[k]), 3)
                                                for k in ["A42", "B53", "C25"]}
    print(json.dumps(ov))
    OUT["overlap"] = ov
    comb = {}
    for nm, mm in X.items():
        r = hz.assess(d, mm)
        rec(nm, "dev", r)
        pc = hz.promotion_check(r)
        comb[nm] = {"dev": ev_stats(d, mm), "promote": pc["promote"], "checks": {k: v for k, v in pc.items() if k != "promote"},
                    "24m": ev_stats(d, mm, "rel_x_24m", "x_24m"), "vs BASE paired": paired(d, mm, base_s),
                    "entry only": ev_stats(d, c.first_months(d, mm))}
        print(nm, json.dumps(comb[nm], default=str))
    OUT["combos"] = comb

    # ---------- val (2022-2023): only rules the teams already read there, plus pre-listed combos that pass dev
    print("\n== val 2022-2023 (same-rule reruns)")
    dv = add_cols(c.load("val"))
    Mv = c.masks(dv)
    val = {}
    vread = ["BASE", "A42", "A53", "A49", "C24", "C25"]
    cv = (dv.eps_yoy < 0) & (dv.d_dil_1y <= 0.02)
    cntv = cv.astype(int) + dv.netbuy182.astype(int) + (dv.oh3_l_pgp <= -0.40).fillna(False).astype(int)
    Xv = {"X1 two-of-three (A42 cond, insider net buy, P/GP disc) in punished >= $10B": dv.P & dv.L & (cntv >= 2),
          "X2 A42 & P/GP own-3y disc <= -0.40": Mv["A42"] & (dv.oh3_l_pgp <= -0.40),
          "X3 any-of-three in punished >= $10B": dv.P & dv.L & (cntv >= 1)}
    for nm in X:
        if comb[nm]["promote"]:
            Mv[nm] = Xv[nm]
            vread.append(nm)
    base_sv = dv.P & (dv.d_dil_1y <= 0.02)
    for k in vread:
        r = hz.assess(dv, Mv[k])
        rec(f"RT1 rerun {k}", "val", r)
        yr = dv.month.dt.year
        val[k] = {"r": ev_stats(dv, Mv[k]), "2022": ev_stats(dv, Mv[k] & (yr == 2022)), "2023": ev_stats(dv, Mv[k] & (yr == 2023)),
                  "24m": ev_stats(dv, Mv[k], "rel_x_24m", "x_24m"), "industry-adjusted": ev_stats(dv, Mv[k], "rel_ind"),
                  "vs BASE paired": paired(dv, Mv[k], base_sv), "entry only": ev_stats(dv, c.first_months(dv, Mv[k])),
                  "without top 3": ev_stats(dv, Mv[k] & ~dv.symbol.isin(dv[Mv[k].fillna(False)].symbol.value_counts().index[:3])),
                  "cyclical part": ev_stats(dv, Mv[k] & dv.cyc), "non-cyclical part": ev_stats(dv, Mv[k] & ~dv.cyc)}
        print(k, json.dumps(val[k], default=str))
    OUT["val"] = val
    (c.T / "RT1_attacks.json").write_text(json.dumps(OUT, indent=1, default=str))


if __name__ == "__main__":
    main()
