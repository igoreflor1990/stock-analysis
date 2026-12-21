"""T-news: earnings/news event dates per company from SEC submissions (point-in-time: filing dates as filed).

Output cache/history/tournament/A_events.pkl: one row per (cik, date, kind) with kind in
  'e202'  8-K with item 2.02 (results of operations) -> earnings release
  'per'   periodic report 10-Q/10-K/20-F/40-F (and amendments excluded)
  '6k'    6-K (foreign private issuer current report)
  '8k'    any other 8-K (company news, not earnings)
Date = trading-day date of the market reaction: filings accepted after 16:00 ET count on the next day (approximation:
acceptanceDateTime in UTC; >= 20:00 UTC treated as after-close; the -1..+2 window absorbs the DST hour).
"""
import gzip, json, time
import pandas as pd
from pipeline import sec, harness as hz
from pipeline.settings import CACHE

OUT = CACHE / "history" / "tournament"
OUT.mkdir(parents=True, exist_ok=True)


def cached(name):
    p = CACHE / "sec" / f"{name}.gz"
    return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else None


def get(url, name):
    j = cached(name)
    if j is not None:
        return j
    time.sleep(0.35)  # keep our own pace <= 3 req/s (another agent also uses SEC)
    return sec.fetch(url, name, max_age_hours=1e9)


def main():
    d = pd.concat([hz.frame("dev"), hz.frame("val")])
    ciks = sorted(d.cik.dropna().astype(int).unique())
    rows = []
    for i, c in enumerate(ciks):
        j = get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", f"sub_{c}")
        pages = [j["filings"]["recent"]]
        for f in j["filings"].get("files", []):
            if f.get("filingTo", "9999") < "2010-01-01":
                continue
            pj = get(f"https://data.sec.gov/submissions/{f['name']}", f"subpage_{f['name'].replace('.json', '')}")
            if pj:
                pages.append(pj)
        for pg in pages:
            df = pd.DataFrame({k: pg[k] for k in ["filingDate", "acceptanceDateTime", "form", "items"]})
            df["cik"] = c
            rows.append(df)
        if i % 50 == 0:
            print(i, len(ciks), flush=True)
    a = pd.concat(rows, ignore_index=True)
    a = a[a.filingDate >= "2010-01-01"]
    acc = pd.to_datetime(a.acceptanceDateTime.str[:19], errors="coerce")
    fd = pd.to_datetime(a.filingDate)
    after = (acc.dt.hour >= 20) & (acc.dt.normalize() == fd)
    a["date"] = fd + pd.to_timedelta(after.astype(int), unit="D")
    a["items"] = a["items"].fillna("")
    kind = pd.Series("other", index=a.index)
    kind[a.form.isin(["8-K"])] = "8k"
    kind[a.form.isin(["8-K"]) & a["items"].str.contains("2.02", regex=False)] = "e202"
    kind[a.form.isin(["10-Q", "10-K", "20-F", "40-F", "10-KT"])] = "per"
    kind[a.form.isin(["6-K"])] = "6k"
    a["kind"] = kind
    a = a[a.kind != "other"][["cik", "date", "filingDate", "form", "items", "kind"]].drop_duplicates()
    a.to_pickle(OUT / "A_events.pkl")
    print(a.kind.value_counts())
    print(a.groupby("cik").kind.apply(lambda s: (s == "e202").sum()).describe())


if __name__ == "__main__":
    main()
