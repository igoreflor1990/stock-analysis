"""Step 2.3 probe: SEC EDGAR coverage for sample tickers and filing types for foreign-HQ names.

Reads the contact header from .env (SEC_USER_AGENT) and never prints it.
Paces requests well under the SEC's 10 per second limit.
Outputs a report to stdout and raw JSON to cache/sec_samples/.
"""
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cache" / "sec_samples"
OUT.mkdir(parents=True, exist_ok=True)


def load_user_agent() -> str:
    text = (ROOT / ".env").read_text()
    m = re.search(r'^SEC_USER_AGENT="?([^"\n]*)"?', text, re.M)
    if not m or "@" not in m.group(1):
        raise SystemExit("SEC_USER_AGENT missing in .env")
    return m.group(1)


S = requests.Session()
S.headers.update({"User-Agent": load_user_agent(), "Accept-Encoding": "gzip, deflate"})
_last = [0.0]


def get(url: str) -> requests.Response:
    for attempt in range(4):
        wait = 0.2 - (time.time() - _last[0])  # at most ~5 requests/second
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        r = S.get(url, timeout=30)
        if r.status_code == 200:
            return r
        print(f"  HTTP {r.status_code} on {url}; retrying")
        time.sleep(2 ** attempt)
    r.raise_for_status()
    return r


# Concepts the methodology needs (us-gaap unless noted). Several have alternates.
CONCEPTS = {
    "Revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "Gross profit": ["GrossProfit"],
    "Cost of revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "Operating income": ["OperatingIncomeLoss"],
    "Operating cash flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "Capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "Stock-based comp": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "D&A": ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet", "DepreciationAndAmortization"],
    "Basic shares (weighted)": ["WeightedAverageNumberOfSharesOutstandingBasic"],
    "Buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "Cash + short-term inv.": ["CashCashEquivalentsAndShortTermInvestments", "CashAndCashEquivalentsAtCarryingValue"],
    "Long-term debt": ["LongTermDebt", "LongTermDebtNoncurrent"],
    "Total assets": ["Assets"],
    "Goodwill": ["Goodwill"],
    "Gross PP&E": ["PropertyPlantAndEquipmentGross"],
    "Net PP&E": ["PropertyPlantAndEquipmentNet"],
    "Receivables": ["AccountsReceivableNetCurrent"],
    "Deferred revenue (current)": ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"],
    "RPO (contracted revenue)": ["RevenueRemainingPerformanceObligation"],
    "Operating lease liability": ["OperatingLeaseLiability"],
    "Finance lease liability": ["FinanceLeaseLiability"],
}


def concept_summary(facts: dict, tags: list[str]) -> str:
    gaap = facts.get("facts", {}).get("us-gaap", {})
    for tag in tags:
        if tag in gaap:
            units = gaap[tag]["units"]
            vals = next(iter(units.values()))
            annual = [v for v in vals if v.get("form") in ("10-K", "20-F", "40-F") and v.get("fp") == "FY"]
            dates = sorted(v["end"] for v in vals)
            latest = max(vals, key=lambda v: (v["end"], v.get("filed", "")))
            return (f"{tag}: {len(vals)} values, {dates[0]} → {dates[-1]}, "
                    f"{len(annual)} annual; latest {latest['end']} = {latest['val']:,} ({latest.get('form')})")
    return "MISSING"


def main():
    tickers = get("https://www.sec.gov/files/company_tickers_exchange.json").json()
    tmap = pd.DataFrame(tickers["data"], columns=tickers["fields"])
    tmap.to_csv(OUT / "company_tickers_exchange.csv", index=False)
    print(f"SEC ticker map: {len(tmap)} tickers; exchanges: {tmap.exchange.value_counts().head(5).to_dict()}")

    for t in ["MSFT", "RNG", "BRZE"]:
        row = tmap[tmap.ticker == t].iloc[0]
        cik = f"{int(row.cik):010d}"
        sub = get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
        (OUT / f"{t}_submissions.json").write_text(json.dumps(sub)[:2_000_000])
        recent = pd.DataFrame(sub["filings"]["recent"])
        print(f"\n=== {t} (CIK {cik}) {sub.get('name')} | SIC {sub.get('sic')} {sub.get('sicDescription')} "
              f"| fiscal year end {sub.get('fiscalYearEnd')} | category: {sub.get('category')}")
        counts = recent.form.value_counts()
        print("  recent filings:", {k: int(counts.get(k, 0)) for k in ["10-K", "10-Q", "8-K", "4", "20-F", "6-K", "DEF 14A"]},
              f"| oldest in 'recent' list: {recent.filingDate.min()}")
        facts = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json").json()
        (OUT / f"{t}_companyfacts.json").write_text(json.dumps(facts))
        print(f"  XBRL concepts available: us-gaap {len(facts['facts'].get('us-gaap', {}))}, "
              f"dei {len(facts['facts'].get('dei', {}))}")
        for name, tags in CONCEPTS.items():
            print(f"  {name:28} {concept_summary(facts, tags)}")
        # latest 10-K: check the business description (Item 1) can be extracted
        k = recent[recent.form == "10-K"].iloc[0]
        url = f"https://www.sec.gov/Archives/edgar/data/{int(row.cik)}/{k.accessionNumber.replace('-', '')}/{k.primaryDocument}"
        html = get(url).text
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"&#160;|&nbsp;", " ", text)
        text = re.sub(r"\s+", " ", text)
        starts = [m.start() for m in re.finditer(r"Item\s*1\.\s*Business", text, re.I)]
        ends = [m.start() for m in re.finditer(r"Item\s*1A\.\s*Risk\s*Factors", text, re.I)]
        if len(starts) >= 2 and len(ends) >= 2:
            sec = text[starts[1]:ends[1]]  # skip the table-of-contents occurrence
            print(f"  10-K {k.filingDate}: Item 1 Business extracted, {len(sec.split()):,} words; "
                  f"opening: \"{sec[:160]}...\"")
        else:
            print(f"  10-K {k.filingDate}: Item 1 headings found {len(starts)}/{len(ends)}; needs a better parser")

    # Filing type for foreign-HQ names in the universe (D-030): 10-K/10-Q filer vs 20-F/40-F
    probe = pd.read_csv(ROOT / "cache/universe_B_probe.csv")
    foreign = probe[probe.foreign & (probe.market_cap >= 1e9)]
    rows = []
    for sym in foreign.symbol:
        m = tmap[tmap.ticker == sym]
        if m.empty:
            rows.append({"symbol": sym, "annual_form": "not in SEC ticker map"})
            continue
        sub = get(f"https://data.sec.gov/submissions/CIK{int(m.iloc[0].cik):010d}.json").json()
        forms = pd.Series(sub["filings"]["recent"]["form"])
        annual = next((f for f in forms if f in ("10-K", "20-F", "40-F")), "none recent")
        rows.append({"symbol": sym, "annual_form": annual, "has_10Q": bool((forms == "10-Q").any())})
    f = pd.DataFrame(rows)
    f.to_csv(OUT / "foreign_filing_types.csv", index=False)
    print(f"\nForeign-HQ names >= $1B: {len(f)}")
    print(f.annual_form.value_counts().to_string())
    for form in ["10-K", "20-F", "40-F"]:
        print(f"  {form}: {', '.join(f[f.annual_form == form].symbol.head(14))}")


if __name__ == "__main__":
    main()
