"""Cheap component inputs (D-023): three yields on enterprise value / price, plus the unprofitable-firm fallback.

Enterprise value = market cap + total debt − cash and short-term investments (latest balance sheet, SEC).
Operating leases are left out of EV, consistent with EBIT (US GAAP books operating-lease cost inside operating costs).
"""
from datetime import date

from . import sec


def _tag(facts, tag, ns="us-gaap"):
    node = facts.get("facts", {}).get(ns, {}).get(tag)
    if not node:
        return {}
    best = {}
    for unit, vals in node["units"].items():
        for v in vals:
            if v.get("start"):
                continue
            if v["end"] not in best or (v.get("filed") or "") > (best[v["end"]].get("filed") or ""):
                best[v["end"]] = {**v, "unit": unit}
    return best


def balance_date(facts) -> str | None:
    """Latest balance-sheet date (from total assets)."""
    ends = set(_tag(facts, "Assets")) | set(_tag(facts, "Assets", "ifrs-full"))
    return max(ends) if ends else None


def _at(facts, tags, end, ns="us-gaap"):
    """First tag in `tags` with a value at the balance-sheet date."""
    for t in tags:
        v = _tag(facts, t, ns).get(end)
        if v is not None:
            return v["val"], t
    return None, None


def total_debt(facts, end) -> tuple[float, str]:
    """Total borrowings at `end`. Returns (value, how it was built)."""
    comb, _ = _at(facts, ["DebtLongtermAndShorttermCombinedAmount"], end)
    if comb is not None:
        return comb, "combined"
    ifrs, t = _at(facts, ["Borrowings"], end, "ifrs-full")
    if ifrs is not None:
        return ifrs, "ifrs borrowings"
    total_lt, _ = _at(facts, ["LongTermDebt"], end)
    if total_lt is None:
        nc, _ = _at(facts, ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleDebtNoncurrent",
                            "ConvertibleNotesPayable", "ConvertibleLongTermNotesPayable", "SeniorNotes", "SeniorLongTermNotes",
                            "LongTermNotesPayable", "OtherLongTermDebtNoncurrent", "DebtInstrumentCarryingAmount"], end)
        nc_ifrs, _ = _at(facts, ["NoncurrentPortionOfNoncurrentBorrowings", "NoncurrentBorrowings"], end, "ifrs-full")
        cur_ifrs, _ = _at(facts, ["CurrentBorrowings", "CurrentPortionOfNoncurrentBorrowings"], end, "ifrs-full")
        if nc is None and nc_ifrs is not None:
            return nc_ifrs + (cur_ifrs or 0), "ifrs parts"
        cur, _ = _at(facts, ["DebtCurrent"], end)
        if cur is not None:
            return (nc or 0) + cur, "noncurrent + current"
        cur_lt, _ = _at(facts, ["LongTermDebtCurrent", "ConvertibleDebtCurrent", "ConvertibleNotesPayableCurrent", "SeniorNotesCurrent"], end)
        total_lt, how = (nc or 0) + (cur_lt or 0), "noncurrent + current part"
        if nc is None and cur_lt is None:
            total_lt, how = 0.0, "no debt reported"
    else:
        how = "long-term total"
        cur, _ = _at(facts, ["DebtCurrent"], end)
        cur_lt, _ = _at(facts, ["LongTermDebtCurrent"], end)
        if cur is not None and cur_lt is not None and cur > cur_lt:   # DebtCurrent includes short-term borrowings
            return total_lt + (cur - cur_lt), how + " + short-term"
    st = sum(_at(facts, [t], end)[0] or 0 for t in ["ShortTermBorrowings", "CommercialPaper"])
    return total_lt + st, how + (" + short-term" if st else "")


def cash(facts, end) -> float | None:
    v, _ = _at(facts, ["CashCashEquivalentsAndShortTermInvestments"], end)
    if v is not None:
        return v
    c, _ = _at(facts, ["CashAndCashEquivalentsAtCarryingValue", "Cash"], end)
    if c is None:
        c, _ = _at(facts, ["CashAndCashEquivalents"], end, "ifrs-full")
        if c is None:
            return None
        st, _ = _at(facts, ["CurrentInvestments", "OtherCurrentFinancialAssets"], end, "ifrs-full")
        return c + (st or 0)
    st, _ = _at(facts, ["ShortTermInvestments", "MarketableSecuritiesCurrent",
                        "AvailableForSaleSecuritiesDebtSecuritiesCurrent"], end)
    return c + (st or 0)


def currency(facts) -> str:
    for ns, tag in sec.CONCEPTS["revenue"]:
        node = facts.get("facts", {}).get(ns, {}).get(tag)
        if node:
            return next(iter(node["units"]))
    return "USD"


def ttm_val(facts, concept, end=None):
    t = sec.ttm(sec.series(facts, concept), end)
    return t["val"] if t else None


def statement_inputs(facts) -> dict:
    """SEC figures in the filer's reporting currency (converted to USD by the caller)."""
    end = balance_date(facts)
    rev = sec.ttm(sec.series(facts, "revenue"))
    if not end or not rev:
        return {"ok": False}
    re_ = rev["end"]
    oi = ttm_val(facts, "operating_income", re_)
    imp = 0.0
    for sr in sec.series_by_tag(facts, "impairment").values():
        t = sec.ttm(sr, re_)
        if t and abs(t["val"]) > abs(imp):
            imp = t["val"]
    gp = ttm_val(facts, "gross_profit", re_)
    if gp is None:
        c = ttm_val(facts, "cost_of_revenue", re_)
        gp = rev["val"] - c if c is not None else None
    debt, how = total_debt(facts, end)
    return {"ok": True, "currency": currency(facts), "balance_date": end, "ttm_end": re_,
            "revenue": rev["val"], "ebit": oi + abs(imp) if oi is not None else None, "gross_profit": gp,
            "ocf": ttm_val(facts, "op_cash_flow", re_), "capex": ttm_val(facts, "capex", re_),
            "sbc": ttm_val(facts, "sbc", re_), "debt": debt, "debt_how": how, "cash": cash(facts, end),
            "leases": sum(_at(facts, [t], end)[0] or 0 for t in ["OperatingLeaseLiability", "FinanceLeaseLiability"])
            or sum(_at(facts, [t], end)[0] or 0 for t in ["OperatingLeaseLiabilityNoncurrent", "OperatingLeaseLiabilityCurrent"])}


def yields(d, fx: dict, cfg: dict):
    """Add EV and the three yields to a per-stock table (D-049). `d` has statement_inputs + Yahoo fields:
    y_marketCap, y_totalDebt, y_currency, price, ntm_eps, eps_ccy. Money converted to USD with `fx`."""
    import numpy as np
    r = d.currency.map(fx)
    for c in ["revenue", "ebit", "gross_profit", "ocf", "capex", "sbc", "debt", "cash", "leases"]:
        d[c + "_usd"] = d[c] * r
    mc = d.y_marketCap
    gap = (d.y_totalDebt - d.leases_usd) - d.debt_usd
    use_y = (gap > cfg["debt_fallback_gap_vs_mcap"] * mc) & d.y_totalDebt.notna()
    d["debt_final"] = np.where(use_y, d.y_totalDebt - d.leases_usd, d.debt_usd)
    d["debt_source"] = np.where(use_y, "Yahoo (ex leases)", "SEC")
    d["ev"] = mc + d.debt_final - d.cash_usd.fillna(0)
    d["ebit_yield"] = d.ebit_usd / d.ev
    d["fcf_sbc_yield"] = (d.ocf_usd - d.capex_usd.abs() - d.sbc_usd) / d.ev
    d["fwd_yield"] = d.ntm_eps * d.eps_ccy.map(fx) / d.price
    d["sbc_to_mcap"] = d.sbc_usd / mc
    d["fwd_yield_sbc_adj"] = d.fwd_yield - d.sbc_to_mcap * (1 - cfg["sbc_tax_rate"])
    d["ev_gp"] = d.ev / d.gross_profit_usd
    return d


def relative_gaps(d, peers, cols):
    """Yield minus the median of the 5 peers and minus the industry median (excluding the stock); averaged (D-049)."""
    import numpy as np
    for y in cols:
        pg = [d.loc[s, y] - d.loc[[p for p in peers.loc[s, "peers"] if p in d.index], y].median()
              if s in peers.index else np.nan for s in d.index]
        ig = [d.loc[s, y] - d[(d.industry == d.loc[s, "industry"]) & (d.index != s)][y].median() for s in d.index]
        d[y + "_vs_peers"], d[y + "_vs_ind"] = pg, ig
        d[y + "_relative"] = d[[y + "_vs_peers", y + "_vs_ind"]].mean(axis=1)
    return d
