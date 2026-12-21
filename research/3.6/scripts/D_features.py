"""Team D features: fundamental momentum, point-in-time from SEC company facts as filed (cached files only, no network).

Output: cache/history/tournament/D_features.pkl, one row per (cik, month) for dev+val panel months (<= 2023-12).
"""
import gzip
import json
from datetime import date, timedelta
from multiprocessing import Pool

import numpy as np
import pandas as pd

from pipeline import harness as hz
from pipeline import sec
from pipeline.settings import CACHE

CUTOFF = "2023-12-31"
OUT = CACHE / "history" / "tournament" / "D_features.pkl"

sec.CONCEPTS["net_income"] = [("us-gaap", "NetIncomeLoss"), ("us-gaap", "ProfitLoss"), ("ifrs-full", "ProfitLoss")]
sec.CONCEPTS["eps_diluted"] = [("us-gaap", "EarningsPerShareDiluted"), ("us-gaap", "EarningsPerShareBasicAndDiluted"),
                               ("ifrs-full", "DilutedEarningsPerShare")]
USE = ["revenue", "cost_of_revenue", "gross_profit", "operating_income", "net_income", "eps_diluted"]
TAGS = {t for c in USE for _, t in sec.CONCEPTS[c]}


def load_facts(cik):
    p = sec.SEC_CACHE / f"facts_{cik}.gz"
    if not p.exists():
        return None
    f = json.loads(gzip.decompress(p.read_bytes()))
    out = {}
    for ns, tags in f.get("facts", {}).items():
        out[ns] = {}
        for t, n in tags.items():
            if t in TAGS:
                units = {u: [v for v in vals if (v.get("filed") or "9999") <= CUTOFF] for u, vals in n["units"].items()}
                out[ns][t] = {"units": {u: v for u, v in units.items() if v}}
    return {"facts": out}


def sue(q, need=6):
    """q: list of quarterly values Q_0..Q_12 (None allowed). Returns (with-drift SUE, no-drift SUE)."""
    X = [q[k] - q[k + 4] if q[k] is not None and q[k + 4] is not None else None for k in range(9)]
    if X[0] is None:
        return None, None
    h = np.array([x for x in X[1:9] if x is not None], dtype=float)
    if len(h) < need:
        return None, None
    sd = h.std(ddof=1)
    if not sd or not np.isfinite(sd):
        return None, None
    return (X[0] - h.mean()) / sd, X[0] / sd


def features(view):
    S = {c: sec.series(view, c) for c in USE}
    rev = [v for v in S["revenue"] if v["start"]]
    if not rev:
        return None
    # latest quarter end: latest end with a quarterly value
    E = sec._d(max(v["end"] for v in rev))
    filed_E = max((v["filed"] or "") for v in rev if v["end"] == E.isoformat())
    qe = [E - timedelta(days=91 * k) for k in range(13)]

    def qs(concept):
        return [sec.quarter_value(S[concept], e) for e in qe]

    R = qs("revenue")
    if R[0] is None:
        return {"E": E, "filed_E": filed_E}
    GP = qs("gross_profit")
    if all(g is None for g in GP[:5]):
        C = qs("cost_of_revenue")
        GP = [r - c if r is not None and c is not None else None for r, c in zip(R, C)]
    OI, NI, EPS = qs("operating_income"), qs("net_income"), qs("eps_diluted")
    o = {"E": E, "filed_E": filed_E}
    yoy = [R[k] / R[k + 4] - 1 if R[k] and R[k + 4] and R[k + 4] > 0 else None for k in range(9)]
    for k in range(4):
        o[f"yoy_{k}"] = yoy[k]
    o["acc1"] = yoy[0] - yoy[1] if None not in (yoy[0], yoy[1]) else None
    o["acc2"] = yoy[0] - yoy[2] if None not in (yoy[0], yoy[2]) else None
    n = 0
    for k in range(4):
        if yoy[k] is not None and yoy[k + 1] is not None and yoy[k] > yoy[k + 1]:
            n += 1
        else:
            break
    o["n_acc"] = n if yoy[0] is not None and yoy[1] is not None else None

    def m(num, k):
        return num[k] / R[k] if num[k] is not None and R[k] and R[k] > 0 else None

    for name, num in [("gm", GP), ("om", OI), ("nm", NI)]:
        a, b = m(num, 0), m(num, 4)
        o[f"{name}_q"] = a
        o[f"d{name}_q"] = a - b if None not in (a, b) else None
        # two-quarter margin trend: average of last two YoY changes
        a1, b1 = m(num, 1), m(num, 5)
        o[f"d{name}_q1"] = a1 - b1 if None not in (a1, b1) else None
    for name, q in [("oi", OI), ("ni", NI), ("rev", R), ("eps", EPS), ("gp", GP)]:
        o[f"sue_{name}"], o[f"sue0_{name}"] = sue(q)
    # consecutive positive operating-income surprises (no-drift sign of X_k)
    X = [OI[k] - OI[k + 4] if OI[k] is not None and OI[k + 4] is not None else None for k in range(4)]
    c = 0
    for x in X:
        if x is not None and x > 0:
            c += 1
        else:
            break
    o["n_oi_up"] = c
    o["oi_ttm"] = sum(OI[:4]) if all(x is not None for x in OI[:4]) else None
    o["rev_ttm_q"] = sum(R[:4]) if all(x is not None for x in R[:4]) else None
    return o


def one(args):
    cik, months = args
    facts = load_facts(cik)
    if facts is None:
        return []
    filed = sorted({v.get("filed") for ns in facts["facts"].values() for n in ns.values()
                    for vals in n["units"].values() for v in vals if v.get("filed")})
    filed = [f for f in filed if f >= "2010-06-01"]
    if not filed:
        return []
    cache = {}
    rows = []
    for mo in months:
        ms = mo.strftime("%Y-%m-%d")
        prior = [f for f in filed if f <= ms]
        if not prior:
            continue
        f = prior[-1]
        if f not in cache:
            try:
                cache[f] = features(sec.as_of(facts, f))
            except Exception as e:  # noqa: BLE001  (bad facts for one filing: leave blank)
                cache[f] = {"err": str(e)[:80]}
        o = cache[f]
        if not o or "E" not in o:
            continue
        if (mo.date() - o["E"]).days > 200:
            continue
        r = {"cik": cik, "month": mo, **o}
        r["fresh_days"] = (mo.date() - date.fromisoformat(o["filed_E"])).days if o.get("filed_E") else None
        rows.append(r)
    return rows


def main():
    d = pd.concat([hz.frame("dev"), hz.frame("val")])
    d = d[d.month <= CUTOFF]
    jobs = [(int(c), sorted(g.month.unique())) for c, g in d.groupby("cik")]
    jobs = [(c, [pd.Timestamp(m) for m in ms]) for c, ms in jobs]
    with Pool(8) as p:
        out = p.map(one, jobs, chunksize=4)
    df = pd.DataFrame([r for rows in out for r in rows])
    df.to_pickle(OUT)
    print(df.shape)
    print(df.drop(columns=["cik", "month", "E", "filed_E"]).describe().T.round(3).to_string())


if __name__ == "__main__":
    main()
