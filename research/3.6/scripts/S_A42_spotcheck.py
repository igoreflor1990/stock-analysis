"""Sealed set: spot-check eps_yoy against the SEC filings themselves (no outcome columns are read).

For 10 company-months flagged by A42 (and 2 extra cases: a derived Q4, a company that stopped trading), re-derive the
EPS pair from the XBRL facts with the source filing (accession, form, filed date), then open that filing's primary
document on EDGAR and look for both numbers in its text.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import A_sue as A  # noqa: E402
from S_A42_features import facts  # noqa: E402
from pipeline import sec  # noqa: E402

rows = pd.read_csv("/private/tmp/claude-501/s/807778857753/scratchpad/sealed_a42_rows.csv", parse_dates=["month"])


def detail(j, tags):
    by_acc = {}
    for ns, t in tags:
        node = j.get("facts", {}).get(ns, {}).get(t)
        if not node:
            continue
        for unit, vals in node["units"].items():
            for v in vals:
                if not v.get("start") or not v.get("filed") or not v.get("accn"):
                    continue
                a = by_acc.setdefault(v["accn"], {"filed": v["filed"], "form": v.get("form"), "vals": {}, "tag": {}})
                k = (A.D(v["start"]), A.D(v["end"]))
                if k not in a["vals"]:
                    a["vals"][k] = v["val"]
                    a["tag"][k] = t
    return by_acc


def doc_text(cik, accn):
    idx = sec.fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/index.json",
                    f"hist_idx_{cik}_{accn}", max_age_hours=24 * 365)
    items = [i["name"] for i in (idx or {}).get("directory", {}).get("item", [])]
    htm = [n for n in items if n.endswith((".htm", ".html")) and not n.startswith(("R", "Financial_Report"))
           and "index" not in n]
    out = ""
    for n in htm[:3]:              # primary document (+ exhibit 99 press release if any)
        t = sec.fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/{n}",
                      f"hist_doc_{cik}_{accn}_{n[:40]}", max_age_hours=24 * 365, as_json=False) or ""
        out += " " + re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&#160;|&nbsp;|&#xa0;", " ", t))
    return out


def find(txt, v):
    s = f"{abs(v):.2f}"
    m = re.search(r"\(?\$?\s?" + re.escape(s) + r"\)?", txt)
    return (txt[max(0, m.start() - 70): m.end() + 10].strip() if m else None)


pick = rows.sample(10, random_state=11)
extra = []
if rows.delisted.any():
    extra.append(rows[rows.delisted].sample(1, random_state=3))
pick = pd.concat([pick] + extra).drop_duplicates(["symbol", "month"])
out = []
for r in pick.itertuples():
    j = facts(int(r.cik))
    q = A.quarterly(j, A.EPS)
    acc = detail(j, A.EPS)
    m = r.month.strftime("%Y-%m-%d")
    vis = [(k, v) for k, v in q.items() if v[2] <= m]
    k, (cur, prior, filed) = vis[-1]
    srcs = [(i, a) for i, a in acc.items() if a["filed"] == filed and any(abs((e - k).days) <= 12 for (s, e) in a["vals"])]
    accn, a = sorted(srcs, key=lambda x: x[0])[0]
    derived = not any(abs((e - k).days) <= 12 and 80 <= (e - s).days <= 100 for (s, e) in a["vals"])
    tag = next((a["tag"][kk] for kk in a["vals"] if abs((kk[1] - k).days) <= 12), None)
    txt = doc_text(int(r.cik), accn)
    if not txt.strip():                       # facts merged from a predecessor CIK: the filing sits under that CIK
        from S_A42_features import PRED
        if int(r.cik) in PRED:
            txt = doc_text(PRED[int(r.cik)], accn)
    out.append({"symbol": r.symbol, "month": r.month.date(), "q_end": k, "eps_cur": cur, "eps_prior_yr": prior,
                "eps_yoy": round(r.eps_yoy, 3), "check_yoy": round((cur - prior) / abs(prior), 3), "q4_derived": derived,
                "tag": tag, "form": a["form"], "filed": filed, "accn": accn,
                "cur_in_doc": find(txt, cur) if not derived else "(derived: FY - 9M)",
                "prior_in_doc": find(txt, prior) if not derived else "(derived: FY - 9M)"})
O = pd.DataFrame(out)
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 90)
print(O[["symbol", "month", "q_end", "eps_cur", "eps_prior_yr", "eps_yoy", "check_yoy", "q4_derived", "tag", "form",
         "filed", "accn"]].to_string(index=False))
for o in out:
    print(f"\n{o['symbol']} {o['q_end']} ({o['form']} {o['accn']}):\n  cur {o['eps_cur']}: {o['cur_in_doc']}\n"
          f"  prior {o['eps_prior_yr']}: {o['prior_in_doc']}")
