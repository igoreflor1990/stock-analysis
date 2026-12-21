"""RT-audit: size of each Form 4 data issue in the C24 inputs."""
import pandas as pd
from pipeline.settings import CACHE
T = CACHE / "history" / "tournament"
p = pd.read_pickle(T / "RT2_trades.pkl")
c = pd.read_pickle(T / "C_trades.pkl")
p["od_first"] = p.first_rel.fillna("").str.contains("Officer|Director", case=False)
key = ["cik", "first_owner", "date", "TRANS_CODE", "shares", "px"]
amend = p[p.DOCUMENT_TYPE.isin(["4/A", "5/A"])]
orig = p[~p.DOCUMENT_TYPE.isin(["4/A", "5/A"])]
dup = amend.merge(orig[key + ["filed"]], on=key, suffixes=("", "_orig"))
print("amendment rows:", len(amend), "| exact duplicates of an original row:", dup.drop_duplicates(key).shape[0])
od = p[p.od_first]
odP = od[(od.TRANS_CODE == "P") & (od.value >= 25e3)]
dupP = dup[dup.od_first & (dup.TRANS_CODE == "P") & (dup.value >= 25e3)]
print("O/D buys >= $25k:", len(odP), " of which 4/A duplicates:", len(dupP), f"(${dupP.value.sum()/1e6:.0f}M)")
dupS = dup[dup.od_first & (dup.TRANS_CODE == "S")]
print("O/D sales 4/A duplicates:", len(dupS), f"(${dupS.value.sum()/1e6:.0f}M)")
# same owner, same day, same shares & price in two different ORIGINAL accessions (refiled 4s)
o2 = orig[orig.od_first].groupby(key).ACCESSION_NUMBER.nunique()
print("same trade in >1 original Form 4 (O/D):", int((o2 > 1).sum()))
# joint filings: first owner not O/D but another owner is
j = p[(p.n_owners > 1)]
print("joint-filing rows:", len(j), "| first owner not O/D but another owner is O/D:", int((~j.od_first & j.any_od).sum()),
      "| P >= $25k among them:", int((~j.od_first & j.any_od & (j.TRANS_CODE == 'P') & (j.value >= 25e3)).sum()))
# same block reported by several affiliated owners (different owner, same issuer/date/shares/price)
k2 = ["cik", "date", "TRANS_CODE", "shares", "px"]
blk = od.groupby(k2).first_owner.nunique()
print("same block reported by >1 O/D owner:", int((blk > 1).sum()), " P blocks:", int((blk[blk > 1].index.get_level_values(2) == "P").sum()))
# missing prices
for code in ["P", "S"]:
    x = od[od.TRANS_CODE == code]
    print(f"O/D {code}: rows {len(x)}, price missing or 0: {int((x.px.isna() | (x.px == 0)).sum())}")
# entity filers flagged as director (funds by deputization)
ent = odP.first_name.fillna("").str.contains(r"\b(LLC|L\.?P\.?|FUND|CAPITAL|PARTNERS|LTD|INC|GROUP|HOLDINGS|TRUST|MANAGEMENT|INVESTMENT)\b", case=False, regex=True)
print("O/D buys >= $25k filed by an entity (fund/company) name:", int(ent.sum()), f"(${odP[ent].value.sum()/1e9:.1f}B of ${odP.value.sum()/1e9:.1f}B)")
print(odP[ent].first_name.value_counts().head(15).to_string())
