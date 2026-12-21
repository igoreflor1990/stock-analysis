"""Quality (D-024) and Dilution (D-024) inputs from SEC filings.

Quality main: gross profit (12 months) ÷ operating assets, where operating assets = total assets − cash and investments
(short- and long-term). Quality small part: steadiness of annual gross margin (standard deviation, up to 5 years).
Dilution: change in split-adjusted basic weighted-average shares, per year over 3 years; 1-year change shown.
"""
import math
from datetime import date

from . import cheap, sec

LT_INVEST = ["LongTermInvestments", "MarketableSecuritiesNoncurrent", "AvailableForSaleSecuritiesDebtSecuritiesNoncurrent",
             "HeldToMaturitySecuritiesNoncurrent"]


def quality(facts) -> dict:
    s = cheap.statement_inputs(facts)
    if not s.get("ok"):
        return {}
    end = s["balance_date"]
    ta, _ = cheap._at(facts, ["Assets"], end)
    if ta is None:
        ta, _ = cheap._at(facts, ["Assets"], end, "ifrs-full")
    lt, _ = cheap._at(facts, LT_INVEST, end)
    if lt is None:
        lt, _ = cheap._at(facts, ["NoncurrentInvestments", "OtherNoncurrentFinancialAssets"], end, "ifrs-full")
    inv = (s["cash"] or 0) + (lt or 0)
    out = {"total_assets": ta, "cash_and_investments": inv, "gross_profit": s["gross_profit"]}
    if ta:
        out["operating_assets"] = ta - inv
    if ta and s["gross_profit"] is not None:
        oa = ta - inv
        out["gp_to_op_assets"] = s["gross_profit"] / oa if oa > 0 else None
        out["gp_to_assets"] = s["gross_profit"] / ta          # Novy-Marx original, shown and tested in Phase 3
    # annual gross margins (fiscal years), most recent 5
    rev = {v["end"]: v["val"] for v in sec.annuals(sec.series(facts, "revenue"))}
    gp = {v["end"]: v["val"] for v in sec.annuals(sec.series(facts, "gross_profit"))}
    cor = {v["end"]: v["val"] for v in sec.annuals(sec.series(facts, "cost_of_revenue"))}
    gms = []
    for e in sorted(rev, reverse=True):
        g = gp.get(e, rev[e] - cor[e] if e in cor else None)
        if g is not None and rev[e] > 0:
            gms.append(g / rev[e])
        if len(gms) == 5:
            break
    out["gm_years"] = len(gms)
    if len(gms) >= 3:
        m = sum(gms) / len(gms)
        out["gm_stdev"] = (sum((x - m) ** 2 for x in gms) / (len(gms) - 1)) ** 0.5
    return out


def dilution(facts, splits: dict[str, float], listed: str | None = None, yahoo_annual: list | None = None,
             as_of: date | None = None) -> dict:
    """Change in split-adjusted basic weighted-average shares (D-024, D-050).

    splits: {date: ratio} from Yahoo; only real split ratios are applied (Yahoo also logs spin-offs as fractional
    "splits"). A value filed before a split that happened after its period end is multiplied by the ratio.
    listed: first periodic SEC report date when within the last 4 years (recent IPO or spin-off). Before listing,
    basic shares exclude preferred stock that converts at the IPO, so the window starts at the first full quarter
    after listing; annualized; needs at least 4 quarters, else 'too new'.
    yahoo_annual: [(fiscal year end, basic average shares)] newest first, used when SEC fiscal-year data is stale.
    """
    as_of = as_of or date.today()

    def real_split(r):
        return any(abs(x - round(x)) < 0.01 * x or abs(x - 1.5) < 0.01 or abs(x - 2.5) < 0.02 for x in (r, 1 / r))

    splits = {d: r for d, r in splits.items() if r > 0 and real_split(r)}
    sr = sec.series(facts, "basic_shares")
    if not sr:
        return {"dil_source": "none"}
    latest = max(sr, key=lambda v: v["end"])["val"]

    def scale(x):  # some filers tagged shares in thousands/millions without scaling (UCTT: "44" for 44.9M)
        if x > 0 and latest / x > 100:
            k = min((1e3, 1e6), key=lambda k: abs(math.log(x * k / latest)))
            if 1 / 3 < x * k / latest < 3:
                return x * k
        return x

    def adj(v):
        f = 1.0
        for d, r in splits.items():
            if v["end"] < d and (v.get("filed") or "") < d:
                f *= r
        return scale(v["val"]) * f

    out = {}
    q = sorted([v for v in sr if v["start"] and 80 <= sec._days(v) <= 100], key=lambda v: v["end"])
    if q:
        last = q[-1]
        e = date.fromisoformat(last["end"])
        prev = [v for v in q if abs((e - date.fromisoformat(v["end"])).days - 365) <= 15]
        if prev:
            out["dil_latest_q_yoy"] = adj(last) / adj(prev[0]) - 1

    if listed:  # recent IPO / spin-off
        post = [v for v in q if v["start"] >= listed]
        if len(post) >= 2:
            yrs = (date.fromisoformat(post[-1]["end"]) - date.fromisoformat(post[0]["end"])).days / 365.25
            if yrs >= 0.95:
                out.update(dil_3y_pa=(adj(post[-1]) / adj(post[0])) ** (1 / yrs) - 1, dil_window_years=round(yrs, 2),
                           dil_source="SEC quarterly, since listing")
                return out
        out["dil_source"] = "too new"
        return out

    ann = sorted(sec.annuals(sr), key=lambda v: v["end"], reverse=True)
    stale = not ann or (as_of - date.fromisoformat(ann[0]["end"])).days > 456
    if stale and yahoo_annual and len(yahoo_annual) >= 2:
        vals = [v for _, v in yahoo_annual]
        out["dil_1y"] = vals[0] / vals[1] - 1
        if len(vals) >= 4:
            out["dil_3y_pa"] = (vals[0] / vals[3]) ** (1 / 3) - 1
        out["dil_source"] = "Yahoo annual (SEC stale)"
        return out
    if len(ann) < 2:
        out["dil_source"] = "too new"
        return out
    out["dil_1y"] = adj(ann[0]) / adj(ann[1]) - 1
    if len(ann) >= 4:
        out["dil_3y_pa"] = (adj(ann[0]) / adj(ann[3])) ** (1 / 3) - 1
    out["dil_source"] = "SEC annual"
    return out
