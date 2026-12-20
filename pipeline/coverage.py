"""Step 2.4 coverage test: for every universe company, which inputs of the agreed method are available?

Usage:  python -m pipeline.coverage [--limit N] [--skip-text] [--label NAME]
Writes cache/coverage/coverage_<label>.csv (one row per company, True/False per input)
and cache/coverage/summary_<label>.md (coverage % per input, by filer type).
"""
import argparse
import re
import time
from datetime import date, timedelta

import pandas as pd
import yfinance as yf

from . import sec
from .settings import CACHE

OUT = CACHE / "coverage"
OUT.mkdir(exist_ok=True)
TODAY = date.today()


# ---------- prices (one batch download) ----------
def price_checks(symbols: list[str]) -> pd.DataFrame:
    px = yf.download(symbols + ["SPY"], period="3y", auto_adjust=True, progress=False, threads=True)
    close, vol = px["Close"], px["Volume"]
    rows = {}
    for s in symbols:
        c = close[s].dropna() if s in close else pd.Series(dtype=float)
        fresh = len(c) and (TODAY - c.index[-1].date()).days <= 5
        rows[s] = {
            "price_fresh": bool(fresh),
            "price_12m_history": len(c) >= 250,                       # Punished: 12-month high
            "price_2y_weekly": len(c.resample("W").last()) >= 104,    # beta: 2 years of weekly returns
            "price_200d": len(c) >= 200,                              # Stabilization: 200-day average
            "volume": bool(s in vol and vol[s].dropna().tail(20).gt(0).all()),
        }
    return pd.DataFrame.from_dict(rows, orient="index")


# ---------- Yahoo per ticker ----------
def yahoo_checks(sym: str, annual_only: bool) -> dict:
    tk = yf.Ticker(sym)
    r, errors = {}, []

    def safe(name, fn):
        try:
            return fn()
        except Exception as e:  # record the failure, keep going
            errors.append(f"{name}:{type(e).__name__}")
            return None

    info = safe("info", lambda: tk.info) or {}
    r["market_cap"] = bool(info.get("marketCap"))
    r["enterprise_value"] = bool(info.get("enterpriseValue"))
    r["forward_eps"] = info.get("forwardEps") is not None
    n_analysts = info.get("numberOfAnalystOpinions") or 0
    r["analysts_3plus"] = n_analysts >= 3
    r["n_analysts"] = n_analysts

    et = safe("eps_trend", lambda: tk.eps_trend)
    ok = et is not None and not et.empty and {"0y", "+1y"} <= set(et.index) and {"current", "90daysAgo"} <= set(et.columns)
    r["eps_trend_ntm_now"] = bool(ok and et.loc[["0y", "+1y"], "current"].notna().all())
    r["eps_trend_90d_ago"] = bool(ok and et.loc[["0y", "+1y"], "90daysAgo"].notna().all())

    ev = safe("eps_revisions", lambda: tk.eps_revisions)
    r["revision_breadth"] = bool(ev is not None and not ev.empty and "+1y" in ev.index
                                 and {"upLast30days", "downLast30days"} <= set(ev.columns)
                                 and ev.loc["+1y", ["upLast30days", "downLast30days"]].notna().all())

    eh = safe("earnings_history", lambda: tk.earnings_history)
    r["earnings_surprise"] = False
    if eh is not None and not eh.empty and {"epsActual", "epsEstimate"} <= set(eh.columns):
        last = eh.dropna(subset=["epsActual", "epsEstimate"])
        r["earnings_surprise"] = bool(len(last) and (TODAY - pd.Timestamp(last.index[-1]).date()).days <= 200)

    re_ = safe("revenue_estimate", lambda: tk.revenue_estimate)
    r["revenue_estimate"] = bool(re_ is not None and not re_.empty and "+1y" in re_.index and "avg" in re_.columns
                                 and pd.notna(re_.loc["+1y", "avg"]))

    ud = safe("upgrades_downgrades", lambda: tk.upgrades_downgrades)
    if ud is not None and not ud.empty:
        d = pd.to_datetime(ud.index).tz_localize(None)
        r["rating_changes_total"] = len(ud)
        r["rating_changes_90d"] = int((d >= pd.Timestamp(TODAY - timedelta(days=90))).sum())
        r["rating_history_from"] = d.min().date().isoformat()
        r["rating_history_5y"] = d.min() <= pd.Timestamp(TODAY - timedelta(days=5 * 365))
        r["rating_target_fields"] = bool("currentPriceTarget" in ud and ud["currentPriceTarget"].gt(0).mean() > 0.5)
    else:
        r.update(rating_changes_total=0, rating_changes_90d=0, rating_history_from=None,
                 rating_history_5y=False, rating_target_fields=False)
    r["rating_changes_any"] = r["rating_changes_total"] > 0

    rec = safe("recommendations", lambda: tk.recommendations)
    r["ratings_mix"] = bool(rec is not None and not rec.empty)

    if annual_only:  # Yahoo quarterly fallback (D-034)
        q = safe("quarterly_income_stmt", lambda: tk.quarterly_income_stmt)
        has = q is not None and not q.empty and "Total Revenue" in q.index
        latest = pd.to_datetime(q.columns).max().date() if has else None
        r["yahoo_quarterly_fallback"] = bool(has and (TODAY - latest).days <= 200 and q.shape[1] >= 5)
        r["financial_currency"] = info.get("financialCurrency")
    r["yahoo_errors"] = ";".join(errors)
    return r


# ---------- SEC per company ----------
def _sum_ttm(facts, a, b):
    """TTM of a − b (e.g., revenue − cost of revenue) when both exist at the same end date."""
    ta, tb = sec.ttm(sec.series(facts, a)), sec.ttm(sec.series(facts, b))
    return ta and tb and ta["end"] == tb["end"]


def sec_checks(cik: int, annual_form: str) -> dict:
    r = {}
    facts = sec.company_facts(cik)
    if not facts:
        return {"xbrl_facts": False}
    r["xbrl_facts"] = True
    S = {c: sec.series(facts, c) for c in sec.CONCEPTS}
    rev = S["revenue"]
    t = sec.ttm(rev)
    r["revenue_ttm"] = bool(t)
    r["data_end"] = t["end"] if t else (max(v["end"] for v in rev) if rev else None)
    r["data_age_days"] = (TODAY - date.fromisoformat(r["data_end"])).days if r["data_end"] else None
    if t:
        prior_end = (date.fromisoformat(t["end"]) - timedelta(days=365)).isoformat()
        prior = [v for v in rev if v["start"] and abs((date.fromisoformat(v["end"]) - date.fromisoformat(prior_end)).days) <= 10]
        r["revenue_prior_ttm"] = bool(prior and sec.ttm(rev, prior[0]["end"]))
    else:
        r["revenue_prior_ttm"] = False
    r["revenue_latest_q_yoy"] = sec.latest_quarter_yoy(rev)
    r["revenue_annual_years"] = len(sec.annuals(rev))

    gp_ttm = sec.ttm(S["gross_profit"])
    r["gross_profit_ttm"] = bool(gp_ttm) or bool(_sum_ttm(facts, "revenue", "cost_of_revenue"))
    gp_years = {v["end"] for v in sec.annuals(S["gross_profit"])} | (
        {v["end"] for v in sec.annuals(S["cost_of_revenue"])} & {v["end"] for v in sec.annuals(rev)})
    r["gross_margin_5y"] = len(gp_years) >= 5
    r["operating_income_ttm"] = bool(sec.ttm(S["operating_income"]))
    for c in ["op_cash_flow", "capex", "sbc", "d_and_a"]:
        r[f"{c}_ttm"] = bool(sec.ttm(S[c]))
    r["basic_shares_4y"] = len(sec.annuals(S["basic_shares"])) >= 4  # 3-year change needs 4 fiscal years

    end = date.fromisoformat(r["data_end"]) if r["data_end"] else TODAY
    for c in ["cash_and_st_inv", "total_assets", "receivables", "deferred_revenue", "rpo", "gross_ppe",
              "net_ppe", "operating_leases", "finance_leases", "debt", "goodwill", "accumulated_depreciation"]:
        now = sec.latest_instant(S[c], end)
        ago = sec.latest_instant(S[c], end - timedelta(days=365))
        r[f"{c}_now"] = bool(now)
        if c in ("receivables", "deferred_revenue", "rpo", "net_ppe"):
            r[f"{c}_1y_ago"] = bool(now and ago)
    r["debt_or_none"] = r["debt_now"] or not any(S["debt"])  # no debt tag at all usually means no debt
    r["gross_ppe_or_derivable"] = r["gross_ppe_now"] or (r["net_ppe_now"] and r["accumulated_depreciation_now"])
    cx, rv = sec.ttm(S["capex"]), sec.ttm(rev)
    r["capex_intensity"] = abs(cx["val"]) / rv["val"] if cx and rv and rv["val"] > 0 and cx["end"] == rv["end"] else None
    return r


def filings_checks(cik: int, annual_form: str, skip_text: bool) -> dict:
    sub = sec.submissions(cik) or {}
    rec = pd.DataFrame(sub.get("filings", {}).get("recent", {}))
    r = {}
    if rec.empty:
        return {"form4_12m": 0}
    yr_ago = (TODAY - timedelta(days=365)).isoformat()
    r["form4_12m"] = int(((rec.form == "4") & (rec.filingDate >= yr_ago)).sum())
    r["form4_any"] = r["form4_12m"] > 0
    r["earnings_8k_12m"] = int(((rec.form == "8-K") & (rec.filingDate >= yr_ago)
                                & rec.get("items", pd.Series("", index=rec.index)).fillna("").str.contains("2.02")).sum())
    if skip_text or annual_form not in ("10-K", "20-F"):
        r["business_text_words"] = None
        return r
    k = rec[rec.form == annual_form]
    if k.empty:
        r["business_text_words"] = 0
        return r
    k = k.iloc[0]
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{k.accessionNumber.replace('-', '')}/{k.primaryDocument}"
    html = sec.fetch(url, f"doc_{cik}_{k.accessionNumber}", max_age_hours=24 * 365, as_json=False) or ""
    r["business_text_words"] = business_words(html, annual_form)
    return r


SEP = r"[\s\.\-–—:]*"
PATTERNS = {
    "10-K": (rf"item{SEP}1{SEP}business", rf"item{SEP}1a{SEP}risk\s*factors"),
    "20-F": (rf"item{SEP}4{SEP}information\s+on\s+the\s+company",
             rf"item{SEP}(4a{SEP}unresolved|5{SEP}operating\s+and\s+financial)"),
}


def business_words(html: str, form: str) -> int:
    """Word count of the business description section (10-K Item 1 / 20-F Item 4); longest candidate wins."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&#160;|&nbsp;|&#xa0;", " ", text, flags=re.I)
    text = re.sub(r"\s+", " ", text)
    start_p, end_p = PATTERNS[form]
    starts = [m.start() for m in re.finditer(start_p, text, re.I)]
    ends = [m.start() for m in re.finditer(end_p, text, re.I)]
    best = 0
    for s in starts:
        e = next((e for e in ends if e > s), None)
        if e:
            n = len(text[s:e].split())
            if n < 80_000:
                best = max(best, n)
    return best


YAHOO_PRICE_COLS = {"price_fresh", "price_12m_history", "price_2y_weekly", "price_200d", "volume", "market_cap",
                    "enterprise_value", "forward_eps", "analysts_3plus", "n_analysts", "eps_trend_ntm_now",
                    "eps_trend_90d_ago", "revision_breadth", "earnings_surprise", "revenue_estimate",
                    "rating_changes_total", "rating_changes_90d", "rating_history_from", "rating_history_5y",
                    "rating_target_fields", "rating_changes_any", "ratings_mix", "yahoo_quarterly_fallback",
                    "financial_currency", "yahoo_errors"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--skip-text", action="store_true")
    ap.add_argument("--label", default="local")
    ap.add_argument("--pause", type=float, default=0.2, help="seconds between Yahoo tickers")
    ap.add_argument("--sec-only", action="store_true", help="redo SEC checks, reuse price/Yahoo columns of the last run")
    a = ap.parse_args()
    if a.sec_only:
        prev = pd.read_csv(OUT / f"coverage_{a.label}.csv")
        u = pd.read_csv(CACHE / "universe.csv").set_index("symbol")
        keep = [c for c in prev.columns if c in YAHOO_PRICE_COLS or c in ("symbol", "industry", "annual_form", "market_cap")]
        rows = []
        for x in prev[keep].to_dict("records"):
            cik = int(u.loc[x["symbol"], "cik"])
            x.update(sec_checks(cik, x["annual_form"]))
            x.update(filings_checks(cik, x["annual_form"], a.skip_text))
            rows.append(x)
        df = pd.DataFrame(rows)
        df.to_csv(OUT / f"coverage_{a.label}.csv", index=False)
        summary = summarize(df)
        (OUT / f"summary_{a.label}.md").write_text(summary)
        print(summary)
        return

    u = pd.read_csv(CACHE / "universe.csv")
    if a.limit:
        u = u.head(a.limit)
    t0 = time.time()
    prices = price_checks(list(u.symbol))
    rows = []
    for i, x in enumerate(u.itertuples(), 1):
        annual_only = x.annual_form != "10-K"
        row = {"symbol": x.symbol, "industry": x.industry, "annual_form": x.annual_form, "market_cap": x.market_cap}
        row.update(prices.loc[x.symbol].to_dict())
        row.update(yahoo_checks(x.symbol, annual_only))
        row.update(sec_checks(int(x.cik), x.annual_form))
        row.update(filings_checks(int(x.cik), x.annual_form, a.skip_text))
        rows.append(row)
        if i % 25 == 0:
            print(f"  {i}/{len(u)}  {time.time() - t0:.0f}s", flush=True)
        time.sleep(a.pause)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"coverage_{a.label}.csv", index=False)
    elapsed = time.time() - t0
    yerr = df.yahoo_errors.fillna("").ne("").sum()
    summary = summarize(df) + f"\n\nRun: {a.label}, {len(df)} companies, {elapsed / 60:.1f} min, Yahoo tickers with any error: {yerr}\n"
    (OUT / f"summary_{a.label}.md").write_text(summary)
    print(summary)


def summarize(df: pd.DataFrame) -> str:
    groups = {"All": df, "10-K filers": df[df.annual_form == "10-K"],
              "20-F/40-F filers": df[df.annual_form.isin(["20-F", "40-F"])], "No annual report yet": df[df.annual_form == "none yet"]}
    bool_cols = [c for c in df.columns if df[c].dtype == bool or set(df[c].dropna().unique()) <= {True, False}]
    bool_cols = [c for c in bool_cols if c not in ("symbol",)]
    lines = ["| Input | " + " | ".join(f"{g} (n={len(d)})" for g, d in groups.items()) + " |",
             "|---|" + "---|" * len(groups)]
    for c in bool_cols:
        cells = []
        for d in groups.values():
            v = d[c].dropna()
            cells.append(f"{v.astype(bool).mean():.0%}" if len(v) else "–")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    if "business_text_words" in df:
        w = df.business_text_words.dropna()
        lines.append(f"| business_text ≥ 1,000 words | {(w >= 1000).mean():.0%} of {len(w)} tested | | | |")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
