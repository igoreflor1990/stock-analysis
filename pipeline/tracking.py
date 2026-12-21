"""Live forward tracking of pre-registered rules (D-060).

No rule passed the history tests with high confidence (D-057, D-059), and both untouched historical test sets are
used. The remaining clean evidence is the future: each month-end, every rule's picks are recorded *before* their
returns exist, then scored against large-company tech peers as time passes. Rules are frozen; changing one means a
new rule name with its own start date.

Per cohort (the last business day of a month), inputs are cut at that date:
- prices to the cohort date's close (Yahoo; the same price/fundamental code as the history panel, pipeline/panel.py);
- SEC figures filed on or before that date (sec.as_of), Form 4 insider purchases filed on or before that date;
- Yahoo consensus estimates from this Mac's daily snapshot on or before that date (D-052), at most 5 days old.
Recording a few days late is therefore still point-in-time. The candidate list (who exists) is today's Yahoo screen:
a company delisted between the cohort date and the run is missed (stated limit).

Public output (data/tracking/): symbols and our own scores only, no Yahoo prices or estimates (D-032).
Private working files: cache/live/<cohort>/.

Usage:
  python -m pipeline.tracking run            # record the latest completed month-end if missing, then score all
  python -m pipeline.tracking record YYYY-MM-DD [--late]
  python -m pipeline.tracking score
"""
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from . import evaluate as ev
from . import history, insiders, panel, sec, universe
from .delisted_panel import clean_mcap
from .settings import CACHE, ROOT, config

RULES_VERSION = "D-060"
LIVE = CACHE / "live"
OUT = ROOT / "data" / "tracking"
RESEARCH = [ROOT / "research" / "3.5" / "scripts", ROOT / "research" / "3.6" / "scripts"]
LARGE = 1e10
HORIZONS = {"1m": 1, "3m": 3, "6m": 6, "12m": 12, "24m": 24}

RULES = {
    # name: plain-English definition (frozen; the code below implements exactly this)
    "discover_top10": "The live Discover screen (D-056): companies >= $10B, punished gate, all components present, "
                      "excluding the most volatile fifth and acquisition-distorted names; top 10 by the D-054 index.",
    "punished_large": "Every company >= $10B whose beta-adjusted fall from its 12-month high vs the S&P 500 is 25% or "
                      "more (the gate alone; the control rule).",
    "earnings_dip": "punished_large, share count up no more than 2% over a year, and the latest quarter's diluted EPS "
                    "below the same quarter a year earlier (A42, D-058; failed outside tech, D-059).",
    "shrinking_shares": "punished_large and the share count lower than a year earlier (net buybacks).",
    "estimates_holding": "punished_large and analysts' next-fiscal-year EPS estimate today at or above its level 90 "
                         "days earlier (price fell, expectations did not). No history test possible on free data.",
    "insider_buying": "punished_large and at least one officer or director bought >= $25k of stock on the open "
                      "market in the last 6 months, routine buyers excluded (D-047).",
}
BENCHMARK = "Equal-weight average of every eligible tech company >= $10B that month (same-size peers)."


# ---------- dates ----------

def latest_cohort(today: date | None = None) -> pd.Timestamp:
    """Last business month-end strictly before today (the month must be complete)."""
    t = pd.Timestamp(today or date.today())
    me = pd.date_range(t - pd.DateOffset(months=2), t, freq="BME")
    return me[me < t.normalize()][-1]


def months_to(cohort: pd.Timestamp, n: int = 13) -> pd.DatetimeIndex:
    """The cohort date and the month-ends before it (an ad-hoc date mid-month is the last element)."""
    me = pd.date_range(end=cohort, periods=n, freq="BME")
    if me[-1] != cohort:
        me = me[1:].append(pd.DatetimeIndex([cohort]))
    return me


# ---------- inputs ----------

def candidates(work: Path) -> pd.DataFrame:
    """Today's listed tech companies (same screen as history.listed_candidates), cached per cohort run."""
    path = work / "candidates.csv"
    if path.exists():
        return pd.read_csv(path, keep_default_na=False, na_values=[""]).dropna(subset=["symbol", "cik"])
    rows = []
    for ind in config()["universe"]["industries"]:
        rows += universe.screen(ind, 2e7)
        time.sleep(0.5)
    d = pd.DataFrame(rows).drop_duplicates("symbol")
    d = d[~d.exchange.fillna("").str.contains("OTC|Other OTC|Pink", case=False)]
    tm = sec.ticker_map()
    d["cik"] = d.symbol.map(lambda s: (tm.get(s.replace("-", ".").upper()) or tm.get(s.upper()) or {}).get("cik"))
    d = d.dropna(subset=["cik"])
    d["cik"] = d.cik.astype(int)
    d.to_csv(path, index=False)
    return d


def prices(symbols: list[str], start: str, end: str, path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_pickle(path)
    frames = []
    for i in range(0, len(symbols), 100):
        for attempt in range(4):
            try:
                frames.append(yf.download(symbols[i:i + 100], start=start, end=end, auto_adjust=False, actions=True,
                                          progress=False, threads=True, group_by="column"))
                break
            except Exception:
                time.sleep(2 ** attempt)
        time.sleep(1)
    px = pd.concat(frames, axis=1)
    px.to_pickle(path)
    return px


def build_panel(cohort: pd.Timestamp, work: Path) -> pd.DataFrame:
    """Panel rows for the 13 month-ends up to the cohort, with pipeline/panel.py's code (same as the history panel)."""
    path = work / "panel.pkl"
    if path.exists():
        return pd.read_pickle(path)
    c = candidates(work)
    px = prices(sorted(set(c.symbol) | {"SPY", "RSP"}), str((cohort - pd.DateOffset(years=4)).date()),
                str((cohort + pd.Timedelta(days=1)).date()), work / "prices.pkl")
    spy = px["Adj Close"]["SPY"].dropna()
    old = panel.MONTHS
    panel.MONTHS = months_to(cohort)
    try:
        fund, rows, done = [], [], set()
        for s, cik in c[["symbol", "cik"]].values:
            cik = int(cik)
            facts = sec.company_facts(cik)               # refetched when the cached copy is > 20 hours old
            sub = sec.submissions(cik) or {}
            rec = pd.DataFrame(sub.get("filings", {}).get("recent", {}))
            per = rec[rec.form.isin(["10-Q", "10-K", "20-F", "40-F"])] if not rec.empty else rec
            first = None if sub.get("filings", {}).get("files") or per.empty else per.filingDate.min()
            sp = px["Stock Splits"][s].dropna() if s in px["Stock Splits"] else pd.Series(dtype=float)
            splits = {str(k.date()): float(v) for k, v in sp[sp > 0].items()}
            if cik not in done:      # one fundamentals block per company (share classes share a CIK)
                done.add(cik)
                try:
                    f = panel.fundamentals_block(cik, splits, first)
                except Exception as e:  # same policy as the history build: keep going, list the failure
                    f = pd.DataFrame([{"cik": cik, "error": f"{type(e).__name__}: {e}"[:200]}])
                fund.append(f)
            if s in px["Adj Close"]:
                b = panel.price_block(s, px, spy, history.shares_history(sec.trim(facts or {})))
                if not b.empty:
                    b["cik"] = cik
                    b["industry"] = c.set_index("symbol").industry.get(s)
                    rows.append(b)
    finally:
        panel.MONTHS = old
    fund = pd.concat(fund, ignore_index=True)
    p = pd.concat(rows, ignore_index=True).merge(fund.drop(columns=[x for x in ["error"] if x in fund]),
                                                  on=["cik", "month"], how="left")
    cs = c.set_index("symbol")
    p = panel.fix_market_caps(p, cs.market_cap, cs.price)
    p["delisted"] = False
    p = clean_mcap(p)
    p.to_pickle(path)
    return p


# ---------- insider purchases: SEC quarterly data sets + Form 4 filings since the latest data set ----------

def _form4_purchases(cik: int, after: str, until: str) -> list[dict]:
    sub = sec.submissions(cik) or {}
    rec = pd.DataFrame(sub.get("filings", {}).get("recent", {}))
    if rec.empty:
        return []
    rec = rec[(rec.form == "4") & (rec.filingDate > after) & (rec.filingDate <= until)]
    out = []
    for acc, doc, filed in rec[["accessionNumber", "primaryDocument", "filingDate"]].values:
        raw_doc = re.sub(r"^xsl[^/]+/", "", doc)
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{raw_doc}"
        x = sec.fetch(url, f"form4_{acc}", max_age_hours=24 * 3650, as_json=False)
        if not x:
            continue
        try:
            root = ET.fromstring(x.encode("utf-8", "replace"))
        except ET.ParseError:
            continue
        owner = root.find("reportingOwner")
        if owner is None:
            continue
        rel = owner.find("reportingOwnerRelationship")
        flag = lambda t: (rel is not None and (rel.findtext(t) or "").strip().lower() in ("1", "true"))
        od = flag("isOfficer") or flag("isDirector")
        ocik = (owner.findtext("reportingOwnerId/rptOwnerCik") or "").strip()
        for t in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
            if (t.findtext("transactionCoding/transactionCode") or "").strip() != "P":
                continue
            try:
                sh = float(t.findtext("transactionAmounts/transactionShares/value"))
                pr = float(t.findtext("transactionAmounts/transactionPricePerShare/value") or "nan")
            except (TypeError, ValueError):
                continue
            out.append({"cik": cik, "RPTOWNERCIK": ocik, "date": pd.Timestamp(t.findtext("transactionDate/value")[:10]),
                        "value": sh * pr, "officer_or_director": od, "filed": filed, "source": "form4"})
    return out


def insider_purchases(cohort: pd.Timestamp, ciks: list[int], work: Path) -> tuple[pd.DataFrame, str]:
    """Purchases known on the cohort date: data sets (filed by then) + Form 4s filed after the latest data set."""
    path = work / "insider_purchases.pkl"
    d = pd.read_csv(CACHE / "insider_purchases.csv", parse_dates=["date"])
    d["filed"] = pd.to_datetime(d.FILING_DATE, format="%d-%b-%Y", errors="coerce")
    ds_end = d.filed.max()
    if path.exists():
        live = pd.read_pickle(path)
    else:
        rows = []
        for cik in ciks:
            rows += _form4_purchases(int(cik), str(ds_end.date()), str(cohort.date()))
        live = pd.DataFrame(rows, columns=["cik", "RPTOWNERCIK", "date", "value", "officer_or_director", "filed", "source"])
        live.to_pickle(path)
    base = d.assign(officer_or_director=d.RPTOWNER_RELATIONSHIP.fillna("").str.contains("Officer|Director", case=False),
                    RPTOWNERCIK=d.RPTOWNERCIK.astype(str), source="dataset")
    cols = ["cik", "RPTOWNERCIK", "date", "value", "officer_or_director", "filed", "source"]
    allp = pd.concat([base[cols], live.assign(filed=pd.to_datetime(live.filed))[cols]], ignore_index=True)
    allp = allp[allp.filed <= cohort].drop_duplicates(["cik", "RPTOWNERCIK", "date", "value"])
    key = set(zip(allp.RPTOWNERCIK, allp.cik, allp.date.dt.year, allp.date.dt.month))
    allp["routine"] = [all((o, c, y - k, m) in key for k in (1, 2, 3))
                       for o, c, y, m in zip(allp.RPTOWNERCIK, allp.cik, allp.date.dt.year, allp.date.dt.month)]
    return allp, f"data sets filed to {ds_end.date()}; Form 4 filings read for punished companies >= $10B after that"


def insider_buyers(allp: pd.DataFrame, cohort: pd.Timestamp) -> pd.Series:
    c = config()["insider_buying"]
    r = allp[allp.officer_or_director & ~allp.routine & (allp.value >= c["min_value_usd"])
             & (allp.date > cohort - pd.Timedelta(days=c["window_days"])) & (allp.date <= cohort)]
    return r.groupby("cik").RPTOWNERCIK.nunique()


# ---------- estimates (this Mac's daily snapshots) ----------

def estimates_rev(cohort: pd.Timestamp) -> tuple[pd.Series, str]:
    files = sorted(p for p in (CACHE / "estimates").glob("*.json") if p.stem <= str(cohort.date()))
    if not files or (cohort - pd.Timestamp(files[-1].stem)).days > 5:
        return pd.Series(dtype=float), "no snapshot within 5 days of the cohort date"
    j = json.loads(files[-1].read_text())
    out = {}
    for s, v in j.items():
        t = ((v or {}).get("eps_trend") or {}).get("+1y") or {}
        cur, old = t.get("current"), t.get("90daysAgo")
        if cur is not None and old not in (None, 0):
            out[s] = (cur - old) / abs(old)
    return pd.Series(out, dtype=float), f"snapshot {files[-1].stem}"


# ---------- rules ----------

def _research():
    for p in RESEARCH:
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import A_sue
    import R3c_common
    import T3_common
    return A_sue, R3c_common, T3_common


def discover(p: pd.DataFrame, cohort: pd.Timestamp, ib: pd.Series, work: Path) -> pd.DataFrame:
    """D-056 locked screen, through the exact research code used for the hold-out check (FINAL_holdout.py)."""
    _, c, t3 = _research()
    t3.FX_CACHE = work / "fx.pkl"

    def fx_table():
        if t3.FX_CACHE.exists():
            return pd.read_pickle(t3.FX_CACHE)
        out = {}
        for cur, (t, usd_per) in t3.FX.items():
            h = yf.Ticker(t).history(start=str((cohort - pd.DateOffset(months=14)).date()),
                                     end=str((cohort + pd.Timedelta(days=1)).date()), auto_adjust=False)["Close"]
            h.index = h.index.tz_localize(None)
            m = h.resample("BME").last()
            m = m[m.index <= cohort]
            m.loc[cohort] = h[h.index <= cohort].iloc[-1]   # rate at the cohort date (mid-month for ad-hoc runs)
            out[cur] = m if usd_per else 1.0 / m
        df = pd.DataFrame(out)
        df["USD"] = 1.0
        df.to_pickle(t3.FX_CACHE)
        return df
    t3.fx_table = fx_table
    q = p[p.month == cohort].copy()
    for col in ["x_12m", "x_24m", "fwd_12m", "fwd_12m_spy", "fwd_24m", "fwd_24m_spy", "fwd_12m_ended",
                "fwd_24m_ended", "exit_reason"]:
        q[col] = np.nan
    orig = ev.load
    ev.load = lambda period="dev": q.copy()
    c.CUT, c.SCRATCH = cohort, work
    c._PX = pd.read_pickle(work / "prices.pkl")
    c._PX = c._PX[c._PX.index <= cohort]
    c._MEAS.pop("live", None)
    for f in ["r3c_prep_live.pkl", "r3c_vol3m.pkl"]:
        (work / f).unlink(missing_ok=True)
    c._insider_buyers = lambda months: pd.DataFrame({"cik": ib.index.astype(int), "month": cohort,
                                                     "insider_buyers": ib.values})
    try:
        d = c.build("live", check_default=True)
    finally:
        ev.load = orig
    mc = ev.eligible(q)[["symbol", "month", "mcap"]]
    d = d.merge(mc, on=["symbol", "month"], how="left")
    d = d[d.mcap >= LARGE].copy()
    d["vol_rank_pun"] = d[d.punished].groupby("month").vol_3m.rank(pct=True)
    d["high_vol"] = d.vol_rank_pun > 0.8
    sel = d.gated & ~d.high_vol & ~d.acq & d["index"].notna()
    # one pick per company: the higher-scoring share class
    return d[sel].sort_values("index", ascending=False).drop_duplicates("cik").head(10)[["symbol", "index"]]


def record(cohort: pd.Timestamp, late: bool = False, adhoc: bool = False) -> dict:
    """adhoc=True: a snapshot on any date, saved to data/tracking/adhoc/ and never counted in the statistics."""
    cohort = pd.Timestamp(cohort)
    out_path = OUT / ("adhoc" if adhoc else "cohorts") / f"{cohort.date()}.json"
    if out_path.exists():
        return json.loads(out_path.read_text())
    work = LIVE / (("adhoc-" if adhoc else "") + str(cohort.date()))
    work.mkdir(parents=True, exist_ok=True)
    p = build_panel(cohort, work)
    e = ev.eligible(p[p.month == cohort]).copy()
    # one row per company: the most traded share class (GOOG/GOOGL count once)
    e = e.sort_values("dollar_vol_3m", ascending=False).drop_duplicates("cik")
    large = e[e.mcap >= LARGE].copy()
    large["d_dil_1y"] = pd.to_numeric(large.d_dil_1y, errors="coerce")
    pun = large[large.excess_decline <= config()["punished"]["gate_excess_decline_max"]]
    # earnings dip input, A_sue code unchanged
    a_sue, _, _ = _research()
    eps = {}
    for cik, sym in pun[["cik", "symbol"]].values:
        j = a_sue.facts(int(cik))
        if j:
            f = a_sue.feats(a_sue.quarterly(j, a_sue.EPS), str(cohort.date()), "eps")
            eps[sym] = f.get("eps_yoy", np.nan)
    pun = pun.assign(eps_yoy=pun.symbol.map(eps))
    allp, ins_note = insider_purchases(cohort, pun.cik.astype(int).unique().tolist(), work)
    ib = insider_buyers(allp, cohort)
    pun = pun.assign(insider_buyers=pun.cik.astype(int).map(ib).fillna(0))
    rev, est_note = estimates_rev(cohort)
    pun = pun.assign(est_rev_90d=pun.symbol.map(rev))
    top = discover(p, cohort, ib, work)
    rules = {
        "discover_top10": top.symbol.tolist(),
        "punished_large": sorted(pun.symbol),
        "earnings_dip": sorted(pun[(pun.d_dil_1y <= 0.02) & (pun.eps_yoy < 0)].symbol),
        "shrinking_shares": sorted(pun[pun.d_dil_1y < 0].symbol),
        "estimates_holding": sorted(pun[pun.est_rev_90d >= 0].symbol) if len(rev) else None,
        "insider_buying": sorted(pun[pun.insider_buyers >= 1].symbol),
    }
    res = {
        "cohort": str(cohort.date()), "recorded": datetime.now().strftime("%Y-%m-%d %H:%M"), "late": late,
        "adhoc": adhoc,
        "rules_version": RULES_VERSION, "benchmark": sorted(large.symbol), "rules": rules,
        "discover_index": {s: round(float(v), 1) for s, v in top.values},
        "coverage": {"eligible": int(len(e)), "large": int(len(large)), "punished_large": int(len(pun)),
                     "eps_yoy_known": int(pun.eps_yoy.notna().sum()), "d_dil_1y_known": int(pun.d_dil_1y.notna().sum()),
                     "estimates_known": int(pun.est_rev_90d.notna().sum()), "insiders": ins_note, "estimates": est_note},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=1))
    pun.to_pickle(work / "punished_large.pkl")   # private audit copy (contains Yahoo-derived values)
    return res


# ---------- scoring ----------

def _nw_t(x: pd.Series, lags: int) -> float:
    """Mean / Newey-West standard error (overlapping monthly cohorts are correlated)."""
    x = x.dropna().values
    n = len(x)
    if n < 6:
        return float("nan")
    u = x - x.mean()
    s = (u @ u) / n
    for k in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k]) / n
    return float(x.mean() / np.sqrt(s / n)) if s > 0 else float("nan")


def _ret(adj: pd.Series, spy: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> tuple[float, bool]:
    """Total return start→end. If the stock stops trading before `end`, hold SPY from its last price (exit rule)."""
    a = adj.dropna()
    a0 = a[a.index <= start]
    if a0.empty:
        return np.nan, False
    a1 = a[a.index <= end]
    r = a1.iloc[-1] / a0.iloc[-1]
    exited = (end - a1.index[-1]).days > 14 and end < spy.index[-1] + pd.Timedelta(days=1)
    if exited:
        s = spy[spy.index <= end]
        r *= s.iloc[-1] / spy[spy.index <= a1.index[-1]].iloc[-1]
    return float(r - 1), bool(exited)


def score(today: date | None = None) -> dict:
    files = sorted((OUT / "cohorts").glob("*.json"))
    cohorts = [json.loads(f.read_text()) for f in files]
    if not cohorts:
        return {}
    syms = sorted({s for c in cohorts for s in c["benchmark"] + [x for v in c["rules"].values() if v for x in v]} | {"SPY"})
    start = min(pd.Timestamp(c["cohort"]) for c in cohorts) - pd.Timedelta(days=10)
    px = yf.download(syms, start=str(start.date()), auto_adjust=False, progress=False, threads=True)["Adj Close"]
    spy = px["SPY"].dropna()
    now = spy.index[-1]
    rows, exits = [], []
    for c in cohorts:
        t0 = pd.Timestamp(c["cohort"])
        for h, k in {**HORIZONS, "to_date": None}.items():
            t1 = now if k is None else t0 + pd.DateOffset(months=k)
            matured = k is None or t1 <= now
            if not matured or t1 <= t0:
                continue
            r = {}
            for s in set(c["benchmark"]) | {x for v in c["rules"].values() if v for x in v}:
                if s in px:
                    r[s], ex = _ret(px[s], spy, t0, t1)
                    if ex:
                        exits.append({"cohort": c["cohort"], "symbol": s, "horizon": h})
            b = np.nanmean([r.get(s, np.nan) for s in c["benchmark"]])
            for name, mem in c["rules"].items():
                if mem is None:
                    continue
                v = [r.get(s, np.nan) for s in mem]
                v = [x for x in v if not np.isnan(x)]
                rows.append({"cohort": c["cohort"], "late": c["late"], "rule": name, "horizon": h, "n": len(v),
                             "ret": np.mean(v) if v else np.nan, "bench": b,
                             "excess": (np.mean(v) - b) if v else np.nan})
    d = pd.DataFrame(rows)
    summary = {}
    for (rule, h), g in d[~d.late].groupby(["rule", "horizon"]):
        g = g.dropna(subset=["excess"])
        lag = (HORIZONS.get(h, 1) or 1) - 1
        summary.setdefault(rule, {})[h] = {
            "cohorts": int(len(g)), "avg_names": round(float(g.n.mean()), 1) if len(g) else 0,
            "mean_excess": round(float(g.excess.mean()), 4) if len(g) else None,
            "share_ahead": round(float((g.excess > 0).mean()), 3) if len(g) else None,
            "t_newey_west": round(_nw_t(g.set_index("cohort").excess, lag), 2) if len(g) >= 6 else None}
    res = {"as_of": str(now.date()), "rules_version": RULES_VERSION, "rules": RULES, "benchmark": BENCHMARK,
           "decision_rule": DECISION_RULE, "summary": summary,
           "cohorts": d.assign(ret=d.ret.round(4), bench=d.bench.round(4), excess=d.excess.round(4))
                        .to_dict(orient="records"),
           "exits_to_review": exits}
    (OUT / "scoreboard.json").write_text(json.dumps(res, indent=1, default=str))
    return res


DECISION_RULE = ("A rule earns 'high confidence' only when at least 24 non-late monthly cohorts have matured at 12 "
                 "months, its mean 12-month excess over same-size peers is at least +3 points, the Newey-West t is at "
                 "least 2, it is ahead in at least 60% of cohorts, and the 24-month excess (where matured) has the "
                 "same sign. Interim readings are descriptive only: no rule is promoted or dropped early on them.")


def main(argv: list[str]) -> None:
    cmd = argv[0] if argv else "run"
    if cmd == "record":
        print(json.dumps(record(pd.Timestamp(argv[1]), late="--late" in argv, adhoc="--adhoc" in argv), indent=1)[:3000])
    elif cmd == "score":
        print(json.dumps(score()["summary"], indent=1))
    else:
        c = latest_cohort()
        work = LIVE / str(c.date())
        busy = work.exists() and time.time() - max(f.stat().st_mtime for f in [work, *work.iterdir()]) < 3 * 3600
        if (OUT / "cohorts" / f"{c.date()}.json").exists():
            pass
        elif busy:   # another run is building this cohort (or failed < 3 hours ago): leave it
            print(f"cohort {c.date()} being built elsewhere; skipped")
            return
        else:
            record(c)
        print(json.dumps(score().get("summary", {}), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
