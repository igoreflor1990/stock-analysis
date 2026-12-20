"""Step 2.3 probe: which Yahoo (yfinance) fields exist, how much history they hold, for 3 sample tickers.

Prints a field-by-field report and saves raw samples to cache/yahoo_samples/.
Sample tickers: MSFT (mega-cap), RNG (mid-cap), BRZE (unprofitable) — chosen in step 2.2.
"""
import json
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cache" / "yahoo_samples"
OUT.mkdir(parents=True, exist_ok=True)
TICKERS = ["MSFT", "RNG", "BRZE"]


def describe(obj):
    if obj is None:
        return "None"
    if isinstance(obj, pd.DataFrame):
        if obj.empty:
            return "EMPTY"
        idx = obj.index
        span = ""
        try:
            dates = pd.to_datetime(idx, errors="coerce")
            if dates.notna().any():
                span = f" | {dates.min().date()} → {dates.max().date()}"
        except Exception:
            pass
        return f"{obj.shape[0]} rows x {obj.shape[1]} cols{span} | cols: {list(obj.columns)[:8]}"
    if isinstance(obj, dict):
        return f"dict with {len(obj)} keys: {list(obj)[:8]}"
    return repr(obj)[:120]


def statement_span(df):
    if df is None or df.empty:
        return "EMPTY"
    cols = pd.to_datetime(df.columns, errors="coerce")
    return f"{df.shape[1]} periods {cols.min().date()} → {cols.max().date()}, {df.shape[0]} line items"


for t in TICKERS:
    tk = yf.Ticker(t)
    print(f"\n=== {t} ===")
    hist = tk.history(period="max", auto_adjust=False)
    print("price history (max):", describe(hist))
    info = tk.info
    keys = ["marketCap", "enterpriseValue", "sharesOutstanding", "trailingEps", "forwardEps",
            "trailingPE", "forwardPE", "numberOfAnalystOpinions", "recommendationKey",
            "targetMeanPrice", "sector", "industry", "country", "beta"]
    print("info:", {k: info.get(k) for k in keys})
    for name in ["income_stmt", "quarterly_income_stmt", "balance_sheet", "quarterly_balance_sheet",
                 "cashflow", "quarterly_cashflow"]:
        print(f"{name}:", statement_span(getattr(tk, name)))
    for name in ["eps_trend", "eps_revisions", "earnings_estimate", "revenue_estimate",
                 "earnings_history", "growth_estimates", "recommendations",
                 "analyst_price_targets", "upgrades_downgrades", "earnings_dates",
                 "insider_transactions"]:
        try:
            v = getattr(tk, name)
            print(f"{name}:", describe(v))
            if isinstance(v, pd.DataFrame) and not v.empty:
                v.to_csv(OUT / f"{t}_{name}.csv")
            elif isinstance(v, dict):
                (OUT / f"{t}_{name}.json").write_text(json.dumps(v, default=str, indent=1))
        except Exception as e:
            print(f"{name}: ERROR {type(e).__name__}: {e}")
    cf = tk.cashflow
    for item in ["Stock Based Compensation", "Capital Expenditure", "Free Cash Flow",
                 "Depreciation And Amortization", "Repurchase Of Capital Stock"]:
        print(f"  cashflow '{item}':", "present" if cf is not None and item in cf.index else "MISSING")
    bs = tk.balance_sheet
    for item in ["Cash Cash Equivalents And Short Term Investments", "Total Debt", "Goodwill",
                 "Gross PPE", "Accounts Receivable", "Current Deferred Revenue", "Ordinary Shares Number"]:
        print(f"  balance '{item}':", "present" if bs is not None and item in bs.index else "MISSING")
    inc = tk.income_stmt
    for item in ["Total Revenue", "Gross Profit", "Operating Income", "EBIT", "Pretax Income", "Tax Provision"]:
        print(f"  income '{item}':", "present" if inc is not None and item in inc.index else "MISSING")
