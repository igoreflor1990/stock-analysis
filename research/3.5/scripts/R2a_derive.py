"""R2a: build disconnect and attribution measures for punished eligible stock-months (dev + val only).

- Fundamentals at the 12-month-high date: cheap.statement_inputs on SEC facts as filed on or before that date
  (sec.as_of). Cached SEC files only (no re-download). Signal-month fundamentals: the panel's c_ fields (same function).
- Industry part: equal-weight buy-and-hold return of the stock's industry from the peak date to the signal date,
  members = eligible names at the month-end on/before the peak (2012-01 membership for 2011 peaks), stock excluded.
- Prices cut at 2023-12-31 right after loading; signal months ≤ 2023-12. Hold-out never read.
Output: scratchpad pickle (path printed).
"""
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from pipeline import cheap, sec
from pipeline import evaluate as ev

OUT = sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/claude-501/s/807778857753/scratchpad/r2a_derived.pkl"
CUT = pd.Timestamp("2023-12-31")

p = ev.load("dev+val")
assert p.month.max() <= CUT
el = ev.eligible(p).copy()
pun = el[el.excess_decline <= -0.25].copy()
pun["peak_date"] = pun.date - pd.to_timedelta(pun.days_since_high, unit="D")
print("punished rows", len(pun), "companies", pun.symbol.nunique())

# ---------------- fundamentals at the peak ----------------
def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan

peak_f = {}
for cik, g in pun.groupby("cik"):
    if pd.isna(cik):
        continue
    f = sec.fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json", f"facts_{int(cik)}",
                  max_age_hours=1e9)
    if not f:
        continue
    f = sec.trim(f)
    filed = sorted({v.get("filed") for n in f["facts"].values() for t in n.values() for vals in t["units"].values()
                    for v in vals if v.get("filed")})
    cache = {}
    for idx, r in g.iterrows():
        day = r.peak_date.strftime("%Y-%m-%d")
        assert day <= "2023-12-31"
        key = max((x for x in filed if x <= day), default=None)
        if key is None:
            continue
        if key not in cache:
            try:
                cache[key] = cheap.statement_inputs(sec.as_of(f, day))
            except Exception as e:  # noqa: BLE001
                cache[key] = {"ok": False, "err": str(e)[:80]}
        peak_f[idx] = cache[key]
print("peak fundamentals found", sum(1 for v in peak_f.values() if v.get("ok")))

for c in ["revenue", "gross_profit", "ebit", "ocf", "capex", "sbc"]:
    pun[f"pk_{c}"] = [num(peak_f.get(i, {}).get(c)) for i in pun.index]
    pun[f"nw_{c}"] = pun[f"c_{c}"].map(num)
pun["pk_ttm_end"] = [peak_f.get(i, {}).get("ttm_end") for i in pun.index]
pun["pk_currency"] = [peak_f.get(i, {}).get("currency") for i in pun.index]
# data breaks: reporting-currency switch or revenue jumping > 3x (shells, reverse mergers, unit errors) -> no comparison
break_ = (pun.pk_currency.notna() & (pun.pk_currency != pun.c_currency)) | ~(pun.nw_revenue / pun.pk_revenue).between(1 / 3, 3)
break_ &= pun.pk_revenue.notna() & pun.nw_revenue.notna()
pun["data_break"] = break_
for c in ["revenue", "gross_profit", "ebit", "ocf", "capex", "sbc"]:
    pun.loc[break_, f"pk_{c}"] = np.nan
pun["new_period"] = (pun.c_ttm_end.astype(str) > pun.pk_ttm_end.astype(str)).astype(float)
pun.loc[pun.pk_ttm_end.isna() | pun.c_ttm_end.isna(), "new_period"] = np.nan


def ratio(a, b):
    return np.where((b > 0) & np.isfinite(a), a / b - 1, np.nan)


pun["d_rev"] = ratio(pun.nw_revenue, pun.pk_revenue)
pun["d_gp"] = ratio(pun.nw_gross_profit, pun.pk_gross_profit)
pun["d_om"] = pun.nw_ebit / pun.nw_revenue - pun.pk_ebit / pun.pk_revenue
fcf = lambda s: (s["ocf"] - s["capex"].abs() - s["sbc"]) / s["revenue"]  # noqa: E731
pun["d_fcf"] = fcf({k: pun[f"nw_{k}"] for k in ["ocf", "capex", "sbc", "revenue"]}) - \
    fcf({k: pun[f"pk_{k}"] for k in ["ocf", "capex", "sbc", "revenue"]})
pun.loc[(pun.nw_revenue <= 0) | (pun.pk_revenue <= 0), ["d_om", "d_fcf"]] = np.nan

# ---------------- industry return over the same window ----------------
px = pd.read_pickle(ev.H / "yahoo_prices.pkl")
adj = px["Adj Close"]
adj = adj[adj.index <= CUT]
del px
adj = adj.ffill(limit=5)
months = np.array(sorted(el.month.unique()))
members = el.groupby(["month", "industry"]).symbol.apply(list).to_dict()


def member_month(day):
    k = months.searchsorted(day, side="right") - 1
    return months[max(k, 0)]


ind_ret, n_ind = [], []
idx_pos = {d: i for i, d in enumerate(adj.index)}
for _, r in pun.iterrows():
    mm = member_month(r.peak_date)
    syms = [s for s in members.get((mm, r.industry), []) if s != r.symbol and s in adj.columns]
    a = adj.loc[:r.date].iloc[-1][syms] if syms else pd.Series(dtype=float)
    b = adj.loc[:r.peak_date].iloc[-1][syms] if syms else pd.Series(dtype=float)
    rr = (a / b - 1).dropna()
    rr = rr.clip(-0.95, 3.0)
    n_ind.append(len(rr))
    ind_ret.append(rr.mean() if len(rr) >= 3 else np.nan)
pun["ind_since_hi"] = ind_ret
pun["n_ind"] = n_ind
pun["mkt_part"] = pun.beta.fillna(1.0) * pun.spy_since_high
pun["ind_part"] = pun.ind_since_hi - pun.spy_since_high
pun["co_part"] = pun.ret_from_high - pun.mkt_part - pun.ind_part
pun["co_share"] = (pun.co_part / pun.ret_from_high).clip(0, 1)

keep = ["symbol", "month", "peak_date", "new_period", "data_break", "d_rev", "d_gp", "d_om", "d_fcf", "ind_since_hi", "n_ind",
        "mkt_part", "ind_part", "co_part", "co_share"] + [c for c in pun.columns if c.startswith(("pk_", "nw_"))]
pun[keep].to_pickle(OUT)
print(pun[["d_rev", "d_gp", "d_om", "d_fcf", "ind_since_hi", "mkt_part", "ind_part", "co_part", "co_share"]]
      .describe().T.round(3))
print("data breaks", int(pun.data_break.sum()), pun[pun.data_break].symbol.unique()[:20])
print("new_period share", pun.new_period.mean(), "n_ind median", np.median(n_ind))
print(OUT)
