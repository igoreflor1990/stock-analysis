"""RT-audit: rebuild C_trades with accession numbers and document types to test
(1) 4/A amendments double counting the original Form 4, (2) joint filings where only the first reporting owner was
kept (drop_duplicates on ACCESSION_NUMBER), (3) the same block reported by several affiliated directors/funds.
2024+ files are never opened. Output: cache/history/tournament/RT2_trades.pkl"""
import zipfile
import pandas as pd
from pipeline import harness as hz
from pipeline.settings import CACHE

ciks = set(pd.concat([hz.frame("dev"), hz.frame("val")]).cik.unique())
frames = []
for y in range(2009, 2024):
    for q in range(1, 5):
        z = zipfile.ZipFile(CACHE / "insider" / f"{y}q{q}_form345.zip")
        rd = lambda n, c: pd.read_csv(z.open(n), sep="\t", usecols=c, dtype=str, on_bad_lines="skip", quoting=3)
        s = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK", "DOCUMENT_TYPE", "DATE_OF_ORIG_SUB"])
        s["cik"] = pd.to_numeric(s.ISSUERCIK, errors="coerce")
        s = s[s.cik.isin(ciks)]
        t = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE",
                                      "SHRS_OWND_FOLWNG_TRANS", "TRANS_ACQUIRED_DISP_CD", "DIRECT_INDIRECT_OWNERSHIP"])
        t = t[t.TRANS_CODE.isin(["P", "S"]) & t.ACCESSION_NUMBER.isin(s.ACCESSION_NUMBER)]
        o = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"])
        o = o[o.ACCESSION_NUMBER.isin(t.ACCESSION_NUMBER)]
        rel = o.RPTOWNER_RELATIONSHIP.fillna("")
        o["is_od"] = rel.str.contains("Officer|Director", case=False)
        agg = o.groupby("ACCESSION_NUMBER").agg(n_owners=("RPTOWNERCIK", "nunique"), any_od=("is_od", "any"),
                                                 first_owner=("RPTOWNERCIK", "first"), first_rel=("RPTOWNER_RELATIONSHIP", "first"),
                                                 first_name=("RPTOWNERNAME", "first"), title=("RPTOWNER_TITLE", "first")).reset_index()
        frames.append(t.merge(s, on="ACCESSION_NUMBER").merge(agg, on="ACCESSION_NUMBER"))
        print(y, q, len(frames[-1]), flush=True)
p = pd.concat(frames).drop_duplicates()
p["date"] = pd.to_datetime(p.TRANS_DATE, format="%d-%b-%Y", errors="coerce")
p["filed"] = pd.to_datetime(p.FILING_DATE, format="%d-%b-%Y", errors="coerce")
p["shares"] = pd.to_numeric(p.TRANS_SHARES, errors="coerce")
p["px"] = pd.to_numeric(p.TRANS_PRICEPERSHARE, errors="coerce")
p["value"] = p.shares * p.px
p["cik"] = p.cik.astype(int)
p = p[(p.filed <= "2023-12-31") & p.date.notna() & (p.date >= "2009-01-01")]
p.to_pickle(CACHE / "history" / "tournament" / "RT2_trades.pkl")
print(p.shape, p.DOCUMENT_TYPE.value_counts().to_dict())
