"""Delisted US tech companies, 2012–2026, for the survivorship-free history study (D-041, D-052).

Yahoo only has prices for companies that still trade, so a study built on it sees only survivors.
This module lists tech companies that STOPPED filing with the SEC (acquired, taken private, bankrupt,
delisted) between 2012-01-01 and mid-2026, maps each to the ticker it traded under, and checks that
mapping against Tiingo's supported-ticker list. Prices are then fetched by pipeline/tiingo_history.py.

Steps:
1. Industry: SEC SIC code (the historical proxy for Yahoo's industry labels; SEC browse-by-SIC lists
   every company ever assigned a code, defunct ones included).
2. Size: largest public float (dei:EntityPublicFloat, the market value of non-insider shares that every
   10-K reports) from the SEC's XBRL "frames", plus largest revenue and assets.
3. Life: first and last periodic report (10-K/10-Q/20-F/40-F) from the submissions JSON.
4. Ticker: SEC's ticker list if still present → inline-XBRL file prefix (e.g. "twtr-20211231.htm") →
   XBRL instance file prefix in the last annual filing's index. Each candidate is validated against
   Tiingo's listing dates (tickers get reused, e.g. WORK).
5. Why it stopped: forms filed near the end (merger proxy, tender offer, 8-K items 1.03 / 5.01, Form 25, 15).

Writes cache/history/delisted.csv. Run: PYTHONPATH=. .venv/bin/python -m pipeline.delisted
"""
import gzip
import io
import re
import zipfile
from datetime import date, timedelta

import pandas as pd
import requests

from . import sec
from .settings import CACHE

HIST = CACHE / "history"
HIST.mkdir(exist_ok=True)
MONTH = 24 * 30  # cache age (hours) for historical SEC data that no longer changes

# SIC codes. "core" matches the set used for the live universe's history (3570-3579, 3661-3679, 3559,
# 3825, 3827, 7370-7374). "adjacent" codes are tech by definition but rare in today's universe; kept
# and flagged so the study can drop them. "broad" codes mix tech and non-tech (payments, staffing,
# catalog retail, satellite/telecom services, crypto/finance): kept only if the name looks like tech,
# and flagged "broad SIC" for review.
SIC_TIERS = {
    "core": [*range(3570, 3580), *range(3661, 3680), 3559, 3825, 3827, *range(7370, 7375)],
    "adjacent": [3651, *range(7375, 7380)],   # household audio/video (consumer electronics); other computer services
    "broad": [7389, 5961, 6199, 4899],
}
BROAD_NAME_HINTS = re.compile(
    r"tech|soft|data|digital|online|internet|net\b|network|web|cloud|cyber|comput|pay|\.com|interactive|"
    r"media|systems|electronic|semicon|wireless|mobile|commerce|labs?\b|games|search|info|solutions|"
    r"logic|micro|silicon|telecom|communications|satellite|crypto|bitcoin|blockchain|platform", re.I)

PERIODIC = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "40-F/A", "10-KT", "10-K405"}
ANNUAL = {"10-K", "20-F", "40-F", "10-KT", "10-K405"}
START, END = date(2012, 1, 1), date(2026, 6, 1)  # stopped filing inside this window
US_EXCHANGES = {"NYSE", "NASDAQ", "AMEX", "NYSE MKT", "NYSE ARCA", "NYSEAMERICAN", "BATS"}
TIINGO_TICKERS_URL = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"  # public, no key


# ---------- 1. companies by SIC ----------
def sic_companies(sic: int) -> list[dict]:
    """Every company the SEC assigns to `sic` (EDGAR company browse, 100 per page, defunct included)."""
    out, start = [], 0
    while True:
        url = (f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic}&type=&dateb=&owner=include"
               f"&start={start}&count=100&output=atom")
        t = sec.fetch(url, f"hist_sic_{sic}_{start}", max_age_hours=MONTH, as_json=False) or ""
        rows = re.findall(r"<company-info>.*?</company-info>", t, re.S)
        for e in rows:
            cik, name = re.search(r"<cik>(\d+)</cik>", e), re.search(r"<name>([^<]*)</name>", e)
            out.append({"cik": int(cik.group(1)), "name": name.group(1).replace("&amp;", "&") if name else "", "sic": sic})
        if len(rows) < 100:
            return out
        start += 100


# ---------- 2. size from XBRL frames ----------
def _frame(ns: str, tag: str, period: str) -> list[dict]:
    j = sec.fetch(f"https://data.sec.gov/api/xbrl/frames/{ns}/{tag}/USD/{period}.json",
                  f"hist_frame_{tag}_{period}", max_age_hours=MONTH)
    return j["data"] if j else []


def size_table() -> pd.DataFrame:
    """Per CIK: largest public float, revenue and total assets reported 2011–2026 (USD)."""
    rows = []
    for y in range(2011, 2027):
        for q in range(1, 5):
            rows += [{"cik": d["cik"], "float": d["val"], "float_date": d["end"]}
                     for d in _frame("dei", "EntityPublicFloat", f"CY{y}Q{q}I")]
        rows += [{"cik": d["cik"], "assets": d["val"]} for d in _frame("us-gaap", "Assets", f"CY{y}Q4I")]
        for tag in ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"):
            rows += [{"cik": d["cik"], "revenue": d["val"]} for d in _frame("us-gaap", tag, f"CY{y}")]
    df = pd.DataFrame(rows)
    # Largest float, ignoring an obvious typo (a value > 10x the next largest, e.g. a figure entered in
    # dollars instead of thousands); companies with a single float figure keep it.
    fl = df.dropna(subset=["float"]).sort_values("float", ascending=False)
    fl = fl[fl.float > 0].groupby("cik").head(2).groupby("cik").agg(
        top=("float", "first"), second=("float", "last"), date_top=("float_date", "first"),
        date_second=("float_date", "last"), n=("float", "size"))
    typo = (fl.n == 2) & (fl.top > 10 * fl.second)
    fl["float"] = fl.top.where(~typo, fl.second)
    fl["float_date"] = fl.date_top.where(~typo, fl.date_second)
    fl = fl[["float", "float_date"]]
    out = pd.concat([fl, df.groupby("cik")[["assets", "revenue"]].max()], axis=1)
    return out.rename(columns={"float": "max_float", "float_date": "max_float_date",
                               "assets": "max_assets", "revenue": "max_revenue"})


# ---------- 3–5. per-company life, ticker candidates, reason ----------
def _filings(sub: dict) -> pd.DataFrame:
    r = sub["filings"]["recent"]
    f = pd.DataFrame({k: r[k] for k in ("form", "filingDate", "items", "primaryDocument", "accessionNumber")})
    f["filingDate"] = pd.to_datetime(f.filingDate).dt.date
    return f


def _first_periodic(sub: dict, recent: pd.DataFrame) -> date | None:
    """Earliest periodic filing; looks into older filing pages only when the recent list is truncated."""
    dates = list(recent[recent.form.isin(PERIODIC)].filingDate)
    for extra in sub["filings"].get("files", []):
        if extra.get("filingTo", "9999") >= "2011-01-01":
            j = sec.fetch(f"https://data.sec.gov/submissions/{extra['name']}", f"hist_{extra['name'][:-5]}",
                          max_age_hours=MONTH)
            if j:
                dates += [date.fromisoformat(d) for d, fm in zip(j["filingDate"], j["form"]) if fm in PERIODIC]
    return min(dates) if dates else None


def _reason(f: pd.DataFrame, last: date) -> tuple[str, str]:
    """Why filings stopped, from forms filed in the 18 months up to ~6 months after the last periodic report."""
    w = f[(f.filingDate >= last - timedelta(days=540)) & (f.filingDate <= last + timedelta(days=200))]
    forms, items = set(w.form), ",".join(w[w.form == "8-K"]["items"].fillna(""))
    evidence = sorted(forms & {"DEFM14A", "PREM14A", "SC 14D9", "SC TO-T", "SC 13E3", "DEFM14C", "S-4", "25-NSE",
                               "25", "15-12B", "15-12G", "15-15D"})
    if "1.03" in items:
        return "bankruptcy", "8-K 1.03 " + " ".join(evidence)
    if "SC 13E3" in forms:
        return "taken private", " ".join(evidence)
    if forms & {"DEFM14A", "PREM14A", "SC 14D9", "SC TO-T", "DEFM14C"} or "5.01" in items:
        return "acquired", " ".join(evidence) + (" 8-K 5.01" if "5.01" in items else "")
    if forms & {"25-NSE", "25"}:
        return "delisted (reason not identified)", " ".join(evidence)
    return "stopped filing (reason not identified)", " ".join(evidence)


def _ticker_candidates(cik: int, sub: dict, f: pd.DataFrame) -> list[tuple[str, str]]:
    """(ticker, source) guesses, most reliable first."""
    cands = [(t.upper(), "sec_tickers") for t in sub.get("tickers") or []]
    per = f[f.form.isin(PERIODIC)]
    for doc in per.primaryDocument.head(8):  # e.g. "twtr-20211231.htm", "znga-10k_20211231.htm"
        m = re.match(r"^([a-z][a-z.]{0,5})-(?:(?:10|20|40)-?[kqf]\w*?_)?(?:19|20)\d{6}", doc or "")
        if m:
            cands.append((m.group(1).upper().replace(".", "-"), "ixbrl_filename"))
    ann = per[per.form.isin(ANNUAL)].head(2)
    for acc in ann.accessionNumber:  # XBRL instance / schema "<ticker>-<yyyymmdd>.xml|.xsd"
        try:
            j = sec.fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/index.json",
                          f"hist_idx_{cik}_{acc}", max_age_hours=MONTH)
        except RuntimeError:  # a few old filing folders return 502 persistently; skip that filing
            j = None
        for it in (j or {}).get("directory", {}).get("item", []):
            m = re.match(r"^([a-z][a-z.]{0,5})-(19|20)\d{6}\.(xml|xsd)$", it["name"])
            if m:
                cands.append((m.group(1).upper().replace(".", "-"), "xbrl_instance"))
    seen, out = set(), []
    for t, s in cands:
        if t not in seen:
            seen.add(t)
            out.append((t, s))
    return out


def cover_symbol(cik: int, f: pd.DataFrame) -> list[tuple[str, str]]:
    """Fallback: dei:TradingSymbol on the XBRL cover page (R1.htm) of the last two annual reports."""
    out = []
    for acc in f[f.form.isin(ANNUAL)].accessionNumber.head(2):
        try:
            t = sec.fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/R1.htm",
                          f"hist_r1_{cik}_{acc}", max_age_hours=MONTH, as_json=False) or ""
        except RuntimeError:
            continue
        i = t.find("Trading Symbol")
        if i >= 0:
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&#160;", " ", t[i:i + 600]))
            m = re.match(r"Trading Symbol ([A-Za-z][A-Za-z.\-]{0,6})\b", txt)
            if m:
                out.append((m.group(1).upper().replace(".", "-"), "xbrl_cover"))
    return out


def tiingo_listings() -> pd.DataFrame:
    """Tiingo's public supported-ticker list (ticker, exchange, assetType, priceCurrency, startDate, endDate)."""
    path = HIST / "supported_tickers.csv.gz"
    if not path.exists() or (date.today() - date.fromtimestamp(path.stat().st_mtime)).days > 7:
        r = requests.get(TIINGO_TICKERS_URL, timeout=60)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            path.write_bytes(gzip.compress(z.read(z.namelist()[0])))
    t = pd.read_csv(path)
    # ETF rows kept: Tiingo labels some old stocks as ETFs (e.g. INFO = IHS Markit, LLL = L3); date checks guard reuse.
    t = t[t.assetType.isin(["Stock", "ETF"]) & (t.priceCurrency == "USD")].copy()
    t["startDate"] = pd.to_datetime(t.startDate, errors="coerce").dt.date
    t["endDate"] = pd.to_datetime(t.endDate, errors="coerce").dt.date
    return t.dropna(subset=["startDate", "endDate"])


def validate(cands: list[tuple[str, str]], first: date, last: date, tl: pd.DataFrame) -> dict:
    """Pick the candidate whose Tiingo listing overlaps the filing life and ends soon after the last report.

    high:   listing ends within 15 months after the last periodic report and starts before it
    medium: listing overlaps the filing life but ends elsewhere (e.g. moved OTC, or ticker reused)
    reused: a later listing uses the same ticker. Tiingo's API serves only the latest listing per ticker
            ("delisted data for tickers that have not yet been recycled", Tiingo symbology docs), so these
            prices can't be fetched on the free API even though the mapping is right.
    """
    best = None
    for i, (t, src) in enumerate(cands):
        for _, r in tl[tl.ticker == t].iterrows():
            overlap = r.startDate <= last and r.endDate >= first
            if not overlap:
                continue
            gap = (r.endDate - last).days
            conf = "high" if -120 <= gap <= 460 and r.startDate <= last else "medium"
            score = (conf == "high", r.assetType == "Stock", r.exchange in US_EXCHANGES, -i, -abs(gap))
            if best is None or score > best["_score"]:
                best = {"_score": score, "ticker": t, "ticker_source": src, "confidence": conf,
                        "tiingo_exchange": r.exchange, "tiingo_asset_type": r.assetType, "tiingo_start": r.startDate, "tiingo_end": r.endDate,
                        "ticker_rows_in_tiingo": int((tl.ticker == t).sum()),
                        "reused": bool((tl[tl.ticker == t].startDate > r.startDate).any())}
    if best is None:
        return {"ticker": cands[0][0] if cands else None, "ticker_source": cands[0][1] if cands else None,
                "confidence": "none"}
    best.pop("_score")
    return best


def build() -> pd.DataFrame:
    # 1. companies by SIC
    comp = {}
    for tier, codes in SIC_TIERS.items():
        for code in codes:
            for c in sic_companies(code):
                comp.setdefault(c["cik"], {**c, "sic_tier": tier})
    df = pd.DataFrame(comp.values()).set_index("cik")
    print(f"SIC lists: {len(df)} companies")

    # 2. size pre-filter: anything that could plausibly have been worth ≥ $1B
    df = df.join(size_table(), how="left")
    big = (df.max_float >= 300e6) | (df.max_revenue >= 100e6) | (df.max_assets >= 300e6)
    df = df[big.fillna(False)]
    print(f"with XBRL size ≥ $300M float / $100M revenue / $300M assets: {len(df)}")

    # exclude today's universe (survivors)
    live = set(pd.read_csv(CACHE / "universe.csv").cik.dropna().astype(int))
    df = df[~df.index.isin(live)]

    tl = tiingo_listings()
    live_tickers = sec.ticker_map()
    rows = []
    for n, (cik, c) in enumerate(df.iterrows(), 1):
        sub = sec.fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"sub_{cik}", max_age_hours=MONTH)
        if not sub:
            continue
        f = _filings(sub)
        per = f[f.form.isin(PERIODIC)]
        if per.empty:
            continue
        last = per.filingDate.max()
        if not (START <= last < END):
            continue  # still filing, or stopped before 2012
        if per.iloc[0].form in ANNUAL - {"10-K", "10-KT", "10-K405"} and (f[f.form == "6-K"].filingDate >= END).any():
            continue  # foreign filer still active (annual 20-F/40-F plus recent 6-Ks)
        if c.sic_tier == "broad" and not BROAD_NAME_HINTS.search(c["name"]):
            continue
        first = _first_periodic(sub, f)
        cands = _ticker_candidates(cik, sub, f)
        v = validate(cands, first, last, tl)
        if v["confidence"] == "none":
            extra = [c2 for c2 in cover_symbol(cik, f) if c2[0] not in {t for t, _ in cands}]
            if extra:
                cands += extra
                v = validate(cands, first, last, tl)
        reason, evidence = _reason(f, last)
        # Reorganisations: a new holding company took over the same ticker (e.g. Avago → Broadcom); not a delisting.
        successor = bool(v.get("ticker") and v["ticker"] in live_tickers and live_tickers[v["ticker"]]["cik"] != cik
                         and v.get("tiingo_end") and v["tiingo_end"] >= date(2026, 12, 1))
        # Listing still open in Tiingo and no successor: probably still trading (e.g. moved to OTC, late filer).
        still_trading = bool(not successor and v.get("tiingo_end") and v["tiingo_end"] >= date(2026, 12, 1))
        rows.append({"cik": cik, "name": sub.get("name") or c["name"], "sic": c.sic, "sic_tier": c.sic_tier,
                     "sic_description": sub.get("sicDescription"), "state": sub.get("stateOfIncorporation"),
                     "first_periodic": first, "last_periodic": last, "last_form": per.iloc[0].form,
                     "max_float_usd": c.max_float, "max_float_date": c.max_float_date,
                     "max_revenue_usd": c.max_revenue, "max_assets_usd": c.max_assets,
                     "candidates": " ".join(f"{t}:{s}" for t, s in cands), **v,
                     "sec_exchanges": " ".join(x for x in sub.get("exchanges") or [] if x),
                     "form25_filed": bool(f.form.isin(["25-NSE", "25"]).any()),
                     "reason": reason, "reason_evidence": evidence.strip(), "successor_listed": successor,
                     "still_trading": still_trading})
        if n % 200 == 0:
            print(f"  {n}/{len(df)} checked, {len(rows)} kept")
    out = pd.DataFrame(rows)
    # A float more than 100x the company's largest assets and revenue is a filing typo (e.g. units): drop it.
    scale = out[["max_assets_usd", "max_revenue_usd"]].max(axis=1)
    bad = out.max_float_usd > 100 * scale
    out["float_typo"] = bad
    out.loc[bad, ["max_float_usd", "max_float_date"]] = None
    # Size: public float understates market cap (insider shares excluded), so ≥ $700M float ≈ ≥ $1B cap.
    # Companies without a float figure (mostly foreign filers) fall back on revenue/assets.
    out["plausible_1b"] = (out.max_float_usd >= 700e6) | (
        out.max_float_usd.isna() & ((out.max_revenue_usd >= 300e6) | (out.max_assets_usd >= 1e9)))
    out["exchange_listed"] = (out.tiingo_exchange.isin(US_EXCHANGES) | out.form25_filed
                              | out.sec_exchanges.str.contains("NYSE|Nasdaq", case=False, na=False))
    out["size_rank_usd"] = out.max_float_usd.fillna(out.max_revenue_usd.fillna(0) * 2)
    out = out.sort_values("size_rank_usd", ascending=False)
    out.to_csv(HIST / "delisted.csv", index=False)
    return out


if __name__ == "__main__":
    d = build()
    print(f"\n{len(d)} delisted tech candidates → {HIST / 'delisted.csv'}")
    print(d.groupby(["confidence"]).size().to_string())
    print(d[d.plausible_1b].groupby(["sic_tier", "confidence"]).size().to_string())
