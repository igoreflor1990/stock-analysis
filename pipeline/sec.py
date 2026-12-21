"""SEC EDGAR client: declared contact header (D-031), paced requests, on-disk cache.

Also turns XBRL company facts into tidy series (fallback tags, annual / quarterly / TTM).
"""
import gzip
import json
import time
from datetime import date, timedelta

import requests

from .settings import CACHE, secret

SEC_CACHE = CACHE / "sec"
SEC_CACHE.mkdir(exist_ok=True)
MIN_INTERVAL = 0.15  # seconds between requests (≈ 6.7/s, under the SEC's 10/s cap)

_session = None
_last = [0.0]


def _get_session():
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": secret("SEC_USER_AGENT"), "Accept-Encoding": "gzip, deflate"})
    return _session


def fetch(url: str, cache_name: str | None = None, max_age_hours: float = 20, as_json: bool = True):
    """GET with pacing, retries with exponential backoff, and a gzip cache on disk."""
    path = SEC_CACHE / f"{cache_name}.gz" if cache_name else None
    if path and path.exists() and (time.time() - path.stat().st_mtime) < max_age_hours * 3600:
        raw = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        return json.loads(raw) if as_json else raw
    s = _get_session()
    for attempt in range(5):
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = s.get(url, timeout=30)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            if path:
                path.write_bytes(gzip.compress(r.content))
            return r.json() if as_json else r.text
        if r.status_code == 404:
            return None
        time.sleep(2 ** attempt)  # 429/5xx: back off
    raise RuntimeError(f"SEC request failed after retries: {url}")


def ticker_map() -> dict:
    """ticker -> {cik, name, exchange} from the SEC's official list."""
    j = fetch("https://www.sec.gov/files/company_tickers_exchange.json", "company_tickers_exchange")
    return {row[2]: {"cik": int(row[0]), "name": row[1], "exchange": row[3]} for row in j["data"]}


def submissions(cik: int) -> dict:
    return fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"sub_{cik}")


def company_facts(cik: int) -> dict | None:
    return fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", f"facts_{cik}")


# ---------- XBRL facts → series ----------
# Ordered fallback tags per figure; us-gaap first, then IFRS (many 20-F filers).
CONCEPTS = {
    "revenue": [("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"), ("us-gaap", "Revenues"),
                ("us-gaap", "SalesRevenueNet"), ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
                ("ifrs-full", "Revenue"), ("ifrs-full", "RevenueFromContractsWithCustomers")],
    "cost_of_revenue": [("us-gaap", "CostOfRevenue"), ("us-gaap", "CostOfGoodsAndServicesSold"),
                        ("us-gaap", "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"),
                        ("us-gaap", "CostOfGoodsSold"), ("ifrs-full", "CostOfSales")],
    "gross_profit": [("us-gaap", "GrossProfit"), ("ifrs-full", "GrossProfit")],
    "operating_income": [("us-gaap", "OperatingIncomeLoss"), ("ifrs-full", "ProfitLossFromOperatingActivities")],
    "op_cash_flow": [("us-gaap", "NetCashProvidedByUsedInOperatingActivities"),
                     ("us-gaap", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
                     ("ifrs-full", "CashFlowsFromUsedInOperatingActivities")],
    "capex": [("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"), ("us-gaap", "PaymentsToAcquireProductiveAssets"),
              ("ifrs-full", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"),
              ("ifrs-full", "PurchaseOfPropertyPlantAndEquipment")],
    "sbc": [("us-gaap", "ShareBasedCompensation"), ("us-gaap", "AllocatedShareBasedCompensationExpense"),
            ("ifrs-full", "AdjustmentsForSharebasedPayments"), ("ifrs-full", "ExpenseFromSharebasedPaymentTransactionsWithEmployees")],
    "d_and_a": [("us-gaap", "DepreciationDepletionAndAmortization"), ("us-gaap", "DepreciationAmortizationAndAccretionNet"),
                ("us-gaap", "DepreciationAndAmortization"), ("us-gaap", "DepreciationAmortizationAndOther"),
                ("us-gaap", "Depreciation"),
                ("ifrs-full", "AdjustmentsForDepreciationAndAmortisationExpense"), ("ifrs-full", "DepreciationAndAmortisationExpense")],
    "basic_shares": [("us-gaap", "WeightedAverageNumberOfSharesOutstandingBasic"),
                     ("us-gaap", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"),
                     ("ifrs-full", "WeightedAverageShares")],
    "cash_and_st_inv": [("us-gaap", "CashCashEquivalentsAndShortTermInvestments"),
                        ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
                        ("ifrs-full", "CashAndCashEquivalents")],
    "total_assets": [("us-gaap", "Assets"), ("ifrs-full", "Assets")],
    # Debt is reported under many tags (total, current/noncurrent parts, convertible and senior notes).
    # Coverage only checks that some debt figure is reported; the exact sum is defined at step 3.1.
    "debt": [("us-gaap", "LongTermDebt"), ("us-gaap", "LongTermDebtNoncurrent"), ("us-gaap", "ConvertibleNotesPayable"),
             ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"), ("us-gaap", "ConvertibleDebtNoncurrent"),
             ("us-gaap", "DebtCurrent"), ("us-gaap", "LongTermDebtCurrent"), ("us-gaap", "ConvertibleDebtCurrent"),
             ("us-gaap", "ConvertibleLongTermNotesPayable"), ("us-gaap", "SeniorNotes"), ("us-gaap", "SeniorNotesCurrent"),
             ("us-gaap", "LongTermNotesPayable"), ("us-gaap", "NotesPayable"), ("us-gaap", "DebtInstrumentCarryingAmount"),
             ("ifrs-full", "NoncurrentPortionOfNoncurrentBorrowings"), ("ifrs-full", "Borrowings")],
    "receivables": [("us-gaap", "AccountsReceivableNetCurrent"), ("ifrs-full", "TradeAndOtherCurrentReceivables"),
                    ("ifrs-full", "CurrentTradeReceivables")],
    "deferred_revenue": [("us-gaap", "ContractWithCustomerLiabilityCurrent"), ("us-gaap", "DeferredRevenueCurrent"),
                         ("ifrs-full", "CurrentContractLiabilities")],
    "rpo": [("us-gaap", "RevenueRemainingPerformanceObligation")],
    "gross_ppe": [("us-gaap", "PropertyPlantAndEquipmentGross"),
                  ("us-gaap", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetBeforeAccumulatedDepreciationAndAmortization")],
    "net_ppe": [("us-gaap", "PropertyPlantAndEquipmentNet"), ("ifrs-full", "PropertyPlantAndEquipment"),
                ("us-gaap", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization")],
    "operating_leases": [("us-gaap", "OperatingLeaseLiability"), ("us-gaap", "OperatingLeaseLiabilityNoncurrent"),
                         ("ifrs-full", "LeaseLiabilities")],
    "finance_leases": [("us-gaap", "FinanceLeaseLiability")],
    "accumulated_depreciation": [("us-gaap", "AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment"),
                                 ("us-gaap", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAccumulatedDepreciationAndAmortization")],
    "goodwill": [("us-gaap", "Goodwill"), ("ifrs-full", "Goodwill")],
    # one-off charges (largest tag per category is used, to avoid double counting overlapping tags)
    "restructuring": [("us-gaap", "RestructuringCharges"), ("us-gaap", "RestructuringCosts"),
                      ("us-gaap", "RestructuringCostsAndAssetImpairmentCharges"),
                      ("us-gaap", "RestructuringSettlementAndImpairmentProvisions")],
    "impairment": [("us-gaap", "GoodwillImpairmentLoss"), ("us-gaap", "AssetImpairmentCharges"),
                   ("us-gaap", "ImpairmentOfIntangibleAssetsExcludingGoodwill"),
                   ("us-gaap", "ImpairmentOfLongLivedAssetsHeldForUse"), ("us-gaap", "ImpairmentOfIntangibleAssetsFinitelived")],
    "acquisitions_paid": [("us-gaap", "PaymentsToAcquireBusinessesNetOfCashAcquired"),
                          ("us-gaap", "PaymentsToAcquireBusinessesGross")],
}
DURATION = {"revenue", "cost_of_revenue", "gross_profit", "operating_income", "op_cash_flow", "capex", "sbc",
            "d_and_a", "basic_shares", "restructuring", "impairment", "acquisitions_paid"}


def _d(s: str) -> date:
    return date.fromisoformat(s)


def series(facts: dict, concept: str) -> list[dict]:
    """All reported values for a figure, merged across fallback tags (first tag wins per period).

    Each item: {start, end, val, filed, form, unit}. Instants have start=None.
    """
    out, seen = [], set()
    for ns, tag in CONCEPTS[concept]:
        node = facts.get("facts", {}).get(ns, {}).get(tag)
        if not node:
            continue
        for unit, vals in node["units"].items():
            for v in vals:
                key = (v.get("start"), v["end"])
                if key in seen:
                    continue
                seen.add(key)
                out.append({"start": v.get("start"), "end": v["end"], "val": v["val"], "filed": v.get("filed"),
                            "form": v.get("form"), "unit": unit})
    # keep the latest-filed value per period (restatements, split-adjusted comparatives)
    best = {}
    for v in out:
        k = (v["start"], v["end"])
        if k not in best or (v["filed"] or "") > (best[k]["filed"] or ""):
            best[k] = v
    return sorted(best.values(), key=lambda v: (v["end"], v["start"] or ""))


def _days(v) -> int:
    return (_d(v["end"]) - _d(v["start"])).days if v["start"] else 0


def annuals(sr: list[dict]) -> list[dict]:
    return [v for v in sr if v["start"] and 350 <= _days(v) <= 380]


def ttm(sr: list[dict], end: str | None = None) -> dict | None:
    """Trailing-12-month value ending at `end` (default: latest period end).

    Annual value if the period is a fiscal year; else latest FY + year-to-date − prior-year year-to-date.
    """
    dur = [v for v in sr if v["start"]]
    if not dur:
        return None
    end = end or max(v["end"] for v in dur)
    yr = annuals(dur)
    for v in yr:
        if v["end"] == end:
            return {"end": end, "val": v["val"], "how": "annual"}
    ytd = [v for v in dur if v["end"] == end and _days(v) < 350]
    if not ytd:
        return None
    cur = max(ytd, key=_days)  # longest year-to-date period ending at `end`
    length = _days(cur)
    prior_end = _d(end) - timedelta(days=365)
    prior = [v for v in dur if abs((_d(v["end"]) - prior_end).days) <= 10 and abs(_days(v) - length) <= 10]
    fy = [v for v in yr if _d(v["end"]) < _d(end) and _d(v["end"]) > prior_end - timedelta(days=10)]
    if not prior or not fy:
        return None
    val = fy[-1]["val"] + cur["val"] - prior[0]["val"]
    return {"end": end, "val": val, "how": "FY + YTD − prior YTD"}


def instant_at(sr: list[dict], target: date, tolerance_days: int = 45) -> dict | None:
    pts = [v for v in sr if not v["start"]]
    near = [v for v in pts if abs((_d(v["end"]) - target).days) <= tolerance_days]
    return min(near, key=lambda v: abs((_d(v["end"]) - target).days)) if near else None


def latest_instant(sr: list[dict], end: date, lookback_days: int = 200) -> dict | None:
    """Most recent balance-sheet value from `lookback_days` before `end` up to 45 days after.

    Some figures are tagged only in the annual report, so the latest quarter may not carry them.
    """
    pts = [v for v in sr if not v["start"] and -lookback_days <= (_d(v["end"]) - end).days <= 45]
    return max(pts, key=lambda v: v["end"]) if pts else None


def latest_quarter_yoy(sr: list[dict]) -> bool:
    """Is a 3-month value available for the latest quarter and the same quarter a year earlier (direct or derivable)?"""
    dur = [v for v in sr if v["start"]]
    if not dur:
        return False
    end = max(v["end"] for v in dur)

    def q_at(e: date) -> bool:
        if any(abs((_d(v["end"]) - e).days) <= 10 and 80 <= _days(v) <= 100 for v in dur):
            return True
        # Q4 derivable: annual − 9-month YTD ending ~3 months earlier
        a = any(abs((_d(v["end"]) - e).days) <= 10 and 350 <= _days(v) <= 380 for v in dur)
        n = any(abs((_d(v["end"]) - (e - timedelta(days=91))).days) <= 12 and 260 <= _days(v) <= 285 for v in dur)
        return a and n

    e = _d(end)
    return q_at(e) and q_at(e - timedelta(days=365))


def series_by_tag(facts: dict, concept: str) -> dict[str, list[dict]]:
    """Like series(), but kept separate per tag (for 'largest tag per category' one-off adjustments)."""
    out = {}
    for ns, tag in CONCEPTS[concept]:
        node = facts.get("facts", {}).get(ns, {}).get(tag)
        if not node:
            continue
        vals = [{"start": v.get("start"), "end": v["end"], "val": v["val"], "filed": v.get("filed"), "form": v.get("form")}
                for unit_vals in node["units"].values() for v in unit_vals]
        best = {}
        for v in vals:
            k = (v["start"], v["end"])
            if k not in best or (v["filed"] or "") > (best[k]["filed"] or ""):
                best[k] = v
        out[tag] = sorted(best.values(), key=lambda v: (v["end"], v["start"] or ""))
    return out


def ttm_near(sr: list[dict], target: date, tolerance_days: int = 20) -> dict | None:
    """TTM value for the reported period end closest to `target` (within tolerance)."""
    ends = sorted({v["end"] for v in sr if v["start"]})
    near = [e for e in ends if abs((_d(e) - target).days) <= tolerance_days]
    if not near:
        return None
    e = min(near, key=lambda e: abs((_d(e) - target).days))
    return ttm(sr, e)


def quarter_value(sr: list[dict], end: date, tolerance_days: int = 12) -> float | None:
    """3-month value for the quarter ending near `end`: reported directly, or derived from year-to-date figures."""
    dur = [v for v in sr if v["start"]]
    at = [v for v in dur if abs((_d(v["end"]) - end).days) <= tolerance_days]
    for v in at:
        if 80 <= _days(v) <= 100:
            return v["val"]
    for v in sorted(at, key=_days):  # YTD ending at `end` minus YTD ending one quarter earlier, same start
        if _days(v) > 100:
            prev = [p for p in dur if p["start"] == v["start"] and 80 <= (_d(v["end"]) - _d(p["end"])).days <= 100]
            if prev:
                return v["val"] - prev[0]["val"]
    return None


_KEEP: set | None = None


def _kept_tags() -> set:
    """Tags any pipeline module reads (found in their source), so point-in-time filtering stays fast."""
    global _KEEP
    if _KEEP is None:
        import re
        from pathlib import Path
        here = Path(__file__).parent
        src = "".join((here / f).read_text() for f in ["sec.py", "cheap.py", "quality.py", "intact.py", "history.py"])
        _KEEP = set(re.findall(r'"([A-Z][A-Za-z0-9]{3,})"', src))
    return _KEEP


def trim(facts: dict) -> dict:
    """Keep only the tags the pipeline uses (much smaller; do this once per company before many as_of calls)."""
    keep = _kept_tags()
    return {"facts": {ns: {t: n for t, n in tags.items() if t in keep} for ns, tags in facts.get("facts", {}).items()}}


def as_of(facts: dict, day: str) -> dict:
    """Point-in-time view: only values filed on or before `day` (ISO date). Later restatements are invisible,
    so a historical test sees what investors could have seen then."""
    out = {}
    for ns, tags in facts.get("facts", {}).items():
        o = {}
        for t, n in tags.items():
            units = {u: [v for v in vals if (v.get("filed") or "9999") <= day] for u, vals in n["units"].items()}
            units = {u: v for u, v in units.items() if v}
            if units:
                o[t] = {"units": units}
        out[ns] = o
    return {"facts": out}
