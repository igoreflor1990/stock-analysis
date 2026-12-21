"""T-news: point-in-time earnings surprise proxies from SEC XBRL (original filings only: earliest 'filed' per period).

Seasonal random walk with drift (Foster 1977; Bernard & Thomas 1989): d_q = X_q - X_{q-4};
SUE = (d_q - mean(d_{q-1..q-8})) / sd(d_{q-1..q-8}), >= 4 past diffs. For revenue and diluted EPS.
Also revenue yoy growth of the latest quarter and its change vs the prior quarter (acceleration).
Only quarters filed on or before the month-end are visible. Output cache/history/tournament/A_sue.pkl
"""
import gzip, json
from datetime import date, timedelta
import numpy as np
import pandas as pd
from pipeline import harness as hz, sec
from pipeline.settings import CACHE

OUT = CACHE / "history" / "tournament"
REV = [("us-gaap", t) for _, t in sec.CONCEPTS["revenue"] if _ == "us-gaap"] + [("ifrs-full", "Revenue")]
EPS = [("us-gaap", "EarningsPerShareDiluted"), ("us-gaap", "EarningsPerShareBasicAndDiluted"),
       ("us-gaap", "EarningsPerShareBasic"), ("ifrs-full", "DilutedEarningsLossPerShare"),
       ("ifrs-full", "BasicAndDilutedEarningsLossPerShare")]
D = date.fromisoformat


def facts(cik):
    p = CACHE / "sec" / f"facts_{cik}.gz"
    return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else None


def quarterly(j, tags):
    """{quarter_end: (cur, prior_year_same_quarter, filed)} where both values come from the SAME filing (the first
    filing that reported the quarter), so splits and restatements are consistent within each pair.
    Q4 (not reported as a 3-month period) = (FY - 9M YTD) from the 10-K and the Q3 10-Q, each pair within one filing."""
    by_acc = {}
    for ns, t in tags:
        node = j.get("facts", {}).get(ns, {}).get(t)
        if not node:
            continue
        for unit, vals in node["units"].items():
            for v in vals:
                if not v.get("start") or not v.get("filed") or not v.get("accn"):
                    continue
                a = by_acc.setdefault(v["accn"], {"filed": v["filed"], "vals": {}})
                a["vals"].setdefault((D(v["start"]), D(v["end"])), v["val"])

    def pair(vals, lo, hi):
        """current period of length lo..hi days (latest end) and the same-length period ~1 year earlier."""
        c = [(s, e) for (s, e) in vals if lo <= (e - s).days <= hi]
        if not c:
            return None
        s, e = max(c, key=lambda k: k[1])
        p = [(s2, e2) for (s2, e2) in c if abs(((e - e2).days) - 364) <= 15]
        return (e, vals[(s, e)], vals[p[0]] if p else None)

    q = {}
    accs = sorted(by_acc.values(), key=lambda a: a["filed"])
    nine = {}
    for a in accs:
        r = pair(a["vals"], 80, 100)
        if r and r[0] not in q:
            q[r[0]] = (r[1], r[2], a["filed"])
        r9 = pair(a["vals"], 260, 285)
        if r9 and r9[0] not in nine:
            nine[r9[0]] = (r9[1], r9[2])
    for a in accs:
        r = pair(a["vals"], 350, 380)
        if not r:
            continue
        e = r[0]
        if any(abs((e - k).days) <= 12 for k in q):
            continue
        n9 = [v for k, v in nine.items() if 80 <= (e - k).days <= 100]
        if n9 and r[2] is not None and n9[0][1] is not None:
            q[e] = (r[1] - n9[0][0], r[2] - n9[0][1], a["filed"])
    return dict(sorted(q.items()))


def feats(q, m, tag):
    vis = [(e, v) for e, v in q.items() if v[2] <= m]
    if not vis:
        return {}
    last = vis[-1][0]
    if (D(m) - last).days > 200:
        return {}
    diffs = [(v[0] - v[1]) if v[1] is not None else np.nan for _, v in vis[::-1][:10]]
    out = {}
    d0 = diffs[0]
    past = np.array([x for x in diffs[1:9] if not np.isnan(x)])
    if not np.isnan(d0) and len(past) >= 4 and past.std(ddof=1) > 0:
        out[f"sue_{tag}"] = (d0 - past.mean()) / past.std(ddof=1)
    cur, pri, _ = vis[-1][1]
    if pri not in (0, None):
        out[f"{tag}_yoy"] = (cur - pri) / abs(pri)
        if len(vis) >= 2:
            c2, p2, _ = vis[-2][1]
            if p2 not in (0, None):
                out[f"{tag}_acc"] = out[f"{tag}_yoy"] - (c2 - p2) / abs(p2)
    out[f"{tag}_qend"] = last
    return out


def main():
    d = pd.concat([hz.frame("dev"), hz.frame("val")])
    rows = []
    for cik, g in d.groupby("cik"):
        j = facts(int(cik))
        if not j:
            continue
        qr, qe = quarterly(j, REV), quarterly(j, EPS)
        for r in g[["symbol", "month"]].itertuples():
            m = r.month.strftime("%Y-%m-%d")
            o = {"symbol": r.symbol, "month": r.month}
            o.update(feats(qr, m, "rev"))
            o.update(feats(qe, m, "eps"))
            rows.append(o)
    f = pd.DataFrame(rows)
    f.to_pickle(OUT / "A_sue.pkl")
    print(f.shape)
    print(f.describe().T)


if __name__ == "__main__":
    main()
