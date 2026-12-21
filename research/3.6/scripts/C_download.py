"""Team C: download SEC Insider Transactions Data Sets 2009Q1-2019Q4 (2009-2011 only to classify 2012+ trades as
routine/non-routine). Polite: one file at a time, >= 0.5 s between requests, declared User-Agent from sec.py."""
import time
from pipeline import sec
from pipeline.settings import CACHE

URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip"
out = CACHE / "insider"
s = sec._get_session()
for y in range(2009, 2020):
    for q in range(1, 5):
        f = out / f"{y}q{q}_form345.zip"
        if f.exists() and f.stat().st_size > 1e6:
            continue
        for attempt in range(5):
            time.sleep(1.0)
            r = s.get(URL.format(y=y, q=q), timeout=120)
            if r.status_code == 200 and r.content[:2] == b"PK":
                f.write_bytes(r.content)
                print(f.name, len(r.content), flush=True)
                break
            print(f.name, "status", r.status_code, flush=True)
            time.sleep(2 ** attempt * 2)
