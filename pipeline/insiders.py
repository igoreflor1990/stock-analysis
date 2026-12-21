"""Insider buying (Intact forward-looking part, D-022, D-047).

History: SEC quarterly Insider Transactions Data Sets (Form 3/4/5, structured TSV), cached in cache/insider/.
Measure: distinct officers/directors with non-routine open-market purchases (code P) of >= min_value
in the last window_days. Routine = the same insider bought in the same calendar month in each of the prior
3 years (Cohen, Malloy & Pomorski 2012). Owners that are only 10% holders are excluded. Bonus only: 0 = neutral.
Filings newer than the latest quarterly file are read from EDGAR daily (Phase 5 pipeline).
"""
import glob
import zipfile

import pandas as pd

from .settings import CACHE, config


def load_purchases(ciks: set[int]) -> pd.DataFrame:
    frames = []
    for f in sorted(glob.glob(str(CACHE / "insider" / "*_form345.zip"))):
        z = zipfile.ZipFile(f)

        def rd(name, cols):
            return pd.read_csv(z.open(name), sep="\t", usecols=cols, dtype=str, on_bad_lines="skip", quoting=3)

        s = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "ISSUERCIK", "ISSUERTRADINGSYMBOL"])
        s["cik"] = s.ISSUERCIK.astype(float).astype(int)
        s = s[s.cik.isin(ciks)]
        t = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE"])
        t = t[(t.TRANS_CODE == "P") & t.ACCESSION_NUMBER.isin(s.ACCESSION_NUMBER)]
        o = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_RELATIONSHIP"])
        o = o[o.ACCESSION_NUMBER.isin(t.ACCESSION_NUMBER)].drop_duplicates("ACCESSION_NUMBER")
        frames.append(t.merge(s, on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER"))
    p = pd.concat(frames).drop_duplicates()
    p["date"] = pd.to_datetime(p.TRANS_DATE, format="%d-%b-%Y", errors="coerce")
    p["value"] = pd.to_numeric(p.TRANS_SHARES, errors="coerce") * pd.to_numeric(p.TRANS_PRICEPERSHARE, errors="coerce")
    rel = p.RPTOWNER_RELATIONSHIP.fillna("")
    p["officer_or_director"] = rel.str.contains("Officer|Director", case=False)
    key = set(zip(p.RPTOWNERCIK, p.cik, p.date.dt.year, p.date.dt.month))
    p["routine"] = [all((o, c, y - k, m) in key for k in (1, 2, 3))
                    for o, c, y, m in zip(p.RPTOWNERCIK, p.cik, p.date.dt.year, p.date.dt.month)]
    return p


def measure(p: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    c = config()["insider_buying"]
    r = p[p.officer_or_director & ~p.routine & (p.value >= c["min_value_usd"])
          & (p.date > as_of - pd.Timedelta(days=c["window_days"])) & (p.date <= as_of)]
    return r.groupby("cik").agg(insider_buyers=("RPTOWNERCIK", "nunique"), insider_usd=("value", "sum"),
                                last_buy=("date", "max"))
