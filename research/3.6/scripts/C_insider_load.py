"""Team C: officer/director open-market purchases (P) and sales (S), 2009Q1-2023Q4, for every CIK in the dev+val
panel (incl. companies that stopped trading). 2024+ files are never opened. Routine flag per Cohen-Malloy-Pomorski
(same insider, same issuer, same calendar month purchase in each of the prior 3 years), as in pipeline/insiders.py.
Output: cache/history/tournament/C_trades.pkl"""
import zipfile

import pandas as pd

from pipeline import harness as hz
from pipeline.settings import CACHE

ciks = set(pd.concat([hz.frame("dev"), hz.frame("val")]).cik.unique())
frames = []
for y in range(2009, 2024):
    for q in range(1, 5):
        f = CACHE / "insider" / f"{y}q{q}_form345.zip"
        z = zipfile.ZipFile(f)

        def rd(name, cols):
            return pd.read_csv(z.open(name), sep="\t", usecols=cols, dtype=str, on_bad_lines="skip", quoting=3)

        s = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK", "DOCUMENT_TYPE"])
        s["cik"] = pd.to_numeric(s.ISSUERCIK, errors="coerce")
        s = s[s.cik.isin(ciks)]
        t = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE",
                                      "SHRS_OWND_FOLWNG_TRANS", "DIRECT_INDIRECT_OWNERSHIP"])
        t = t[t.TRANS_CODE.isin(["P", "S"]) & t.ACCESSION_NUMBER.isin(s.ACCESSION_NUMBER)]
        o = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"])
        o = o[o.ACCESSION_NUMBER.isin(t.ACCESSION_NUMBER)].drop_duplicates("ACCESSION_NUMBER")
        x = t.merge(s, on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER")
        frames.append(x)
        print(f.name, len(x), flush=True)
p = pd.concat(frames).drop_duplicates()
p["date"] = pd.to_datetime(p.TRANS_DATE, format="%d-%b-%Y", errors="coerce")
p["filed"] = pd.to_datetime(p.FILING_DATE, format="%d-%b-%Y", errors="coerce")
p["shares"] = pd.to_numeric(p.TRANS_SHARES, errors="coerce")
p["px"] = pd.to_numeric(p.TRANS_PRICEPERSHARE, errors="coerce")
p["value"] = p.shares * p.px
p["after"] = pd.to_numeric(p.SHRS_OWND_FOLWNG_TRANS, errors="coerce")
p["cik"] = p.cik.astype(int)
p = p[(p.filed <= "2023-12-31") & p.date.notna() & (p.date >= "2009-01-01")]
rel = p.RPTOWNER_RELATIONSHIP.fillna("")
title = p.RPTOWNER_TITLE.fillna("").str.upper()
p["officer"] = rel.str.contains("Officer", case=False)
p["director"] = rel.str.contains("Director", case=False)
p["od"] = p.officer | p.director
p["ceo_cfo"] = title.str.contains(r"CEO|CFO|CHIEF EXECUTIVE|CHIEF FINANCIAL|PRESIDENT") & p.officer
p["ceo_cfo_strict"] = title.str.contains(r"CEO|CFO|CHIEF EXECUTIVE|CHIEF FINANCIAL") & p.officer
buy = p[p.TRANS_CODE == "P"]
key = set(zip(buy.RPTOWNERCIK, buy.cik, buy.date.dt.year, buy.date.dt.month))
p["routine"] = [(c == "P") and all((o, k, y - i, m) in key for i in (1, 2, 3))
                for c, o, k, y, m in zip(p.TRANS_CODE, p.RPTOWNERCIK, p.cik, p.date.dt.year, p.date.dt.month)]
keep = ["cik", "RPTOWNERCIK", "RPTOWNERNAME", "TRANS_CODE", "date", "filed", "shares", "px", "value", "after",
        "DIRECT_INDIRECT_OWNERSHIP", "officer", "director", "od", "ceo_cfo", "ceo_cfo_strict", "routine", "RPTOWNER_TITLE"]
p[keep].to_pickle(CACHE / "history" / "tournament" / "C_trades.pkl")
b = p[(p.TRANS_CODE == "P") & p.od]
print("O/D purchases", len(b), "issuers", b.cik.nunique(), "routine share", round(b.routine.mean(), 3))
print(b.groupby(b.date.dt.year).size().to_string())
