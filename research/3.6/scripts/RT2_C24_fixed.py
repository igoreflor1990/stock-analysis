"""RT-audit: C24 recomputed on cleaned Form 4 data.
F1 (data fixes): joint filings count as O/D if ANY reporting owner is an officer/director; Form 4/A and 5/A rows that
re-report a trade already in an original filing are dropped (the original's filing date is what was public); the same
trade filed twice, or the same block reported by several affiliated owners, is counted once (earliest filing).
F2 (definition check, not a bug): F1 without fund/company entities that are 'directors by deputization'.
Also: Z and ZG are the same company (CIK 1617640): one row per company-month (higher dollar volume kept)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from RT2_common import frame
from pipeline import harness as hz
from pipeline.settings import CACHE
T = CACHE / "history" / "tournament"

p = pd.read_pickle(T / "RT2_trades.pkl")
p = p[p.any_od].copy()
amend = p.DOCUMENT_TYPE.isin(["4/A", "5/A"])
k4 = ["cik", "first_owner", "date", "TRANS_CODE"]
orig_keys = set(map(tuple, p.loc[~amend, k4].values))
p = p[~(amend & pd.Series([tuple(x) in orig_keys for x in p[k4].values], index=p.index))]
p = p.sort_values("filed").drop_duplicates(["cik", "first_owner", "date", "TRANS_CODE", "shares", "px"])
p = p.drop_duplicates(["cik", "date", "TRANS_CODE", "shares", "px"])          # same block, affiliated owners
buy = p[p.TRANS_CODE == "P"]
key = set(zip(buy.first_owner, buy.cik, buy.date.dt.year, buy.date.dt.month))
p["routine"] = [(c == "P") and all((o, k, y - i, m) in key for i in (1, 2, 3))
                for c, o, k, y, m in zip(p.TRANS_CODE, p.first_owner, p.cik, p.date.dt.year, p.date.dt.month)]
p["entity"] = p.first_name.fillna("").str.contains(
    r"\b(?:LLC|L\.?P\.?|FUND|CAPITAL|PARTNERS|LTD|INC|GROUP|HOLDINGS|TRUST|MANAGEMENT|INVESTMENTS?)\b", case=False, regex=True)


def feats(tr, pairs):
    g_tr = dict(tuple(tr.groupby("cik")))
    rows = []
    for cik, g in pairs.groupby("cik"):
        t = g_tr.get(cik)
        for m in g.month:
            r = {"cik": cik, "month": m, "nb": 0, "usd": 0.0, "usd_s": 0.0}
            if t is not None:
                w = t[(t.filed <= m) & (t.date > m - pd.Timedelta(days=182))]
                b = w[(w.TRANS_CODE == "P") & ~w.routine & (w.value >= 25e3)]
                r.update(nb=b.first_owner.nunique(), usd=b.value.sum(), usd_s=w[w.TRANS_CODE == "S"].value.sum())
            rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = {}
    for per in ["dev", "val"]:
        d = frame(per)
        d = d.sort_values("dollar_vol_3m", ascending=False)
        d1 = d[~d.duplicated(["cik", "month"])].sort_index()          # Z/ZG: one row per company-month
        base = hz.assess(d, d.C24)
        dd = hz.assess(d1, d1.C24)
        pairs = d1[d1.P][["cik", "month"]].drop_duplicates()
        res = {"as reported": base, "dedupe Z/ZG": dd}
        for tag, tr in [("F1 data fixes", p), ("F2 = F1 without fund entities", p[~p.entity])]:
            f = feats(tr, pairs)
            x = d1.reset_index().merge(f, on=["cik", "month"], how="left").set_index("index")
            m = x.P & (x.nb.fillna(0) >= 1) & (x.usd.fillna(0) > x.usd_s.fillna(0))
            res[tag] = hz.assess(x, m)
            if tag.startswith("F1"):
                chg = pd.DataFrame({"old": x.C24, "new": m})
                print(per, "F1 flags: kept", int((chg.old & chg.new).sum()), "dropped", int((chg.old & ~chg.new).sum()),
                      "added", int((~chg.old & chg.new).sum()))
                print("   dropped:", x[chg.old & ~chg.new].groupby("symbol").size().to_dict())
                print("   added:", x[~chg.old & chg.new].groupby("symbol").size().to_dict())
        for k, r in res.items():
            print(per, f"{k:32s}", {z: r.get(z) for z in ["n_events", "n_names", "excess_vs_bench", "median_event_vs_bench",
                                                         "precision", "t_yearly", "years_positive", "top_name", "top_name_share"]})
            if k != "as reported":
                hz.record("RT-audit", f"C24 {k}", per, r, question="tournament-audit")
        out[per] = res
