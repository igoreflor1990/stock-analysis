"""Sealed set: A42 inputs (D-058) for every sealed company-month, built WITHOUT reading any outcome column.

eps_yoy and its helper columns exactly as research/3.6/scripts/A_sue.py defines them (A_sue.quarterly / A_sue.feats,
same tag order, first-filing values, Q4 = FY − 9M rule, 200-day recency, quarter visible only if filed by the
month-end). Only change: for companies whose CIK changed in a reorganisation (13 survivors in sealed.PREDECESSORS,
6 stopped-trading companies in sealed_delisted.PREDECESSORS), the predecessor's facts are merged in first, as the
sealed panel's fundamentals were.
Output: cache/history/sealed/A42_features.pkl (symbol, month, sue_rev, rev_yoy, rev_acc, rev_qend, sue_eps, eps_yoy,
eps_acc, eps_qend).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import A_sue as A  # noqa: E402
from pipeline import sealed, sealed_delisted  # noqa: E402

S = sealed.S
PRED = {**sealed.PREDECESSORS, **sealed_delisted.PREDECESSORS}   # survivors' and stopped-trading reorganisations


def facts(cik: int):
    f = A.facts(cik)
    old = PRED.get(cik)
    if not old:
        return f
    g = A.facts(old) or {}
    out = {"facts": {}}
    for src in (g, f or {}):
        for ns, tags in src.get("facts", {}).items():
            for t, node in tags.items():
                o = out["facts"].setdefault(ns, {}).setdefault(t, {"units": {}})
                for u, vals in node["units"].items():
                    o["units"].setdefault(u, []).extend(vals)
    return out


def main():
    p = pd.read_pickle(S / "panel_sealed.pkl")[["symbol", "cik", "month"]]   # no outcome columns are read
    rows, missing = [], []
    for cik, g in p.groupby("cik"):
        j = facts(int(cik))
        if not j:
            missing.append(int(cik))
            qr = qe = {}
        else:
            qr, qe = A.quarterly(j, A.REV), A.quarterly(j, A.EPS)
        for r in g[["symbol", "month"]].itertuples():
            m = r.month.strftime("%Y-%m-%d")
            o = {"symbol": r.symbol, "month": r.month}
            o.update(A.feats(qr, m, "rev"))
            o.update(A.feats(qe, m, "eps"))
            rows.append(o)
    f = pd.DataFrame(rows)
    f.to_pickle(S / "A42_features.pkl")
    print(f.shape, "companies without a facts file:", missing)


if __name__ == "__main__":
    main()
