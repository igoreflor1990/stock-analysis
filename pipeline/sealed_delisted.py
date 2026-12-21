"""Large NON-tech companies that stopped trading (2012–2026), added to the sealed test set before it is opened.

Stage 4 of the methodology tournament (research/3.6_tournament_protocol.md, D-058: "companies that stopped trading are
added before opening"). The locked rule A42 acts only on companies with a market cap of at least $10B, so only large
companies are needed to close the survivorship gap that matters for it.

Method (same as pipeline/delisted.py, whose functions are imported unchanged):
1. Size first: largest public float (dei:EntityPublicFloat, SEC XBRL frames 2011–2026) ≥ $7B, a proxy for a market
   cap ≥ $10B (float excludes insider shares). Companies with no float figure (mostly foreign 20-F/40-F filers) fall
   back on largest US-GAAP revenue ≥ $3.5B (delisted.py ranks those at 2× revenue, so the same $7B line).
2. Industry: the SEC SIC code from each company's submissions file. Kept: every code except finance and real estate
   (6000–6799), utilities (4900–4949), the tech codes already covered by delisted.py (SIC_TIERS core + adjacent) and
   non-operating / government codes (≥ 8880). ADD_BACK: SIC codes inside the excluded ranges that today's sealed
   survivors carry in a sealed sector (natural-gas pipelines 4922/4923 → Oil & Gas Midstream; health plans 6324 →
   Healthcare Plans; oil and mineral royalty traders 6792/6795 → Energy / Basic Materials). Without them the
   add-back would miss companies whose surviving peers are in the set.
3. Life, ticker, Tiingo validation, reason it stopped: delisted.py's helpers. Stopped filing 2012-01 .. 2026-06.
   Excluded: today's sealed candidates (by CIK), their predecessor CIKs (sealed.PREDECESSORS), every tech list.
4. Prices: Tiingo free plan through tiingo_history.py's state file, quotas and fetch_one (40 requests/hour, 450
   symbols/month), largest first, capped per run. Files go to cache/history/prices/{TICKER}.csv like the tech set,
   so delisted_panel.load_prices reads them unchanged. Fetches are recorded under "sealed_done"/"sealed_failed" in
   tiingo_state.json, separate from the tech lists.
5. Panel rows: exactly delisted_panel.build (load_prices trimming, price_block, exit rule, fundamentals_block,
   delisted=True, exit_reason), industry and sector from SIC via the survivors' most common Yahoo labels; the
   implausible-share-basis guard of delisted_panel.combined; then sealed.combine (which re-runs clean_mcap).

Run (each step resumable):
  PYTHONPATH=. .venv/bin/python -m pipeline.sealed_delisted list
  PYTHONPATH=. nohup .venv/bin/python -u -m pipeline.sealed_delisted fetch --max 65 >> cache/logs/sealed_tiingo.log 2>&1 &
  PYTHONPATH=. .venv/bin/python -m pipeline.sealed_delisted panel
No forward-return statistic is computed here (the set is sealed).
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime

import numpy as np
import pandas as pd

from . import delisted as dl, delisted_panel as dp, panel, sealed, sec, tiingo_history as th
from .settings import CACHE, secret

H = CACHE / "history"
S = sealed.S
LIST = S / "delisted_nontech.csv"
FLOAT_MIN = 7e9
REV_FALLBACK = 3.5e9
TECH_SICS = set(dl.SIC_TIERS["core"]) | set(dl.SIC_TIERS["adjacent"])
ADD_BACK = {4922, 4923, 6324, 6792, 6795}
FLOAT_TYPO_X = 20    # float > 20x the company's largest assets and revenue = filing typo (delisted.py uses 100x; checked:
                     # the largest genuine ratio here is ABIOMED 12x; 20x catches ENLK 48x, TLIS 31x, VWE 44x, CELP 78x)

# Holding-company reorganisations among companies that stopped trading: the ticker continued under a new CIK, and
# Tiingo's series for that ticker covers both. Successor CIK -> predecessor CIK; facts merged (predecessor first),
# as sealed.PREDECESSORS does for survivors. The predecessor is not added as a separate company.
PREDECESSORS = {
    1618921: 104207,    # WBA  Walgreens Boots Alliance <- Walgreen Co (2014 reorganisation)
    1532063: 885721,    # ESRX Express Scripts Holding <- Express Scripts Inc (2012, with the Medco deal)
    1623613: 69499,     # MYL  Mylan N.V. <- Mylan Inc. (2015 inversion)
    1732845: 1636023,   # WRK  WestRock Co (2018) <- WRKCo (WestRock 2015-2018)
    1678531: 1578318,   # EVHC Envision Healthcare Corp <- Envision Healthcare Holdings (2016 AmSurg merger)
    1578845: 884629,    # AGN  Allergan plc (Actavis plc 2013) <- Actavis Inc / Watson. Tiingo's AGN series is this lineage
                        #      (closes ~$144 in Oct 2013 and ~$300 in Mar 2015, continuous through the Allergan Inc deal)
}
# Tiingo series that join two companies under one ticker: (ticker, first day, last day) of the part that belongs to
# the CIK. Checked against Tiingo's listing dates and SEC filing dates.
SEGMENTS = {
    1483096: ("WPZ", "2015-02-03", None),    # Access Midstream renamed Williams Partners; WPZ before = the old partnership
                                             # (WPZ closes ~$50-55 in Dec 2014, continuous through the merger)
    884905: ("PX", None, "2018-10-31"),      # Praxair until the Linde merger; the series then jumps to one P10 Inc row (2025)
    1179060: ("ENLK", None, "2019-01-25"),   # EnLink Midstream Partners LP (mis-mapped to ENLC, the parent LLC)
    1161154: ("ETP", None, None),            # Sunoco Logistics, renamed Energy Transfer Partners in 2017 (Tiingo ETP
                                             # 2002-02..2018-10 = this lineage); mis-mapped to ETO
}
# SEC share counts in the wrong unit (implied share count ~570x the count filed from 2013-09 on): market cap blanked
# (never eligible) for these months. Not caught by clean_mcap because the error sits at the start of the series.
BAD_SHARE_UNITS = {1179060: [("2012-01-01", "2013-08-31")]}   # ENLK: 50,656M-79,509M units vs 88.7M in 2013-09
# US-listed ADS instead of the OTC ordinary line, and ADS ratios read from the companies' own annual reports (cover /
# Item 12): market cap = ADS price x (ordinary shares / ratio).
TICKER_OVERRIDE = {936402: "SHPG"}            # Shire: NASDAQ ADS (SHPGF is the OTC ordinary share)
ADR_RATIO = {
    936402: 3,      # Shire 10-K 2017: "American Depositary Shares, each representing three Ordinary Shares"
    1115837: 2,     # MTS 20-F 2022: "each of which represents two ordinary shares" (five before May 2010)
    1954042: 10,    # ZEEKR 20-F 2024: "each representing ten ordinary shares"
    1302362: 2,     # Mechel 20-F 2021: "common ADSs, each representing two common shares"
}
EXCLUDE = {
    850693: "Allergan Inc (to 2015): Tiingo's AGN series is Actavis/Allergan plc's; Allergan Inc's own prices are not "
            "on the free API (survivorship gap)",
    1012569: "Energy Transfer Partners (old, to 2017): mapped to ETE (= today's ET); its own prices are not on the free "
             "API (survivorship gap)",
    1772757: "DraftKings 2020-2022 entity: reorganised into the listed DKNG (sealed survivor), not a delisting",
    1319764: "VWR Funding: subsidiary debt filer; parent VWR Corp was < $5B",
    1465264: "HD Supply, Inc.: operating subsidiary; the listed parent HD Supply Holdings (1573097) is used",
}


def log(msg: str):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def sic_ok(sic: int) -> bool:
    if not sic or sic < 100 or sic >= 8880 or sic in TECH_SICS:
        return False
    if sic in ADD_BACK:
        return True
    return not (6000 <= sic <= 6799 or 4900 <= sic <= 4949)


def _survivor_sics() -> pd.DataFrame:
    c = sealed.candidates()
    c["sic"] = [int((sec.fetch(f"https://data.sec.gov/submissions/CIK{int(k):010d}.json", f"sub_{int(k)}",
                               max_age_hours=24 * 365) or {}).get("sic") or 0) for k in c.cik]
    return c


def _excluded_ciks() -> set[int]:
    ex = set(sealed.candidates().cik.astype(int)) | set(sealed.PREDECESSORS.values())
    ex |= set(pd.read_csv(H / "listed_candidates.csv").cik.dropna().astype(int))
    ex |= set(pd.read_csv(CACHE / "universe.csv").cik.dropna().astype(int))
    ex |= set(pd.read_csv(H / "delisted.csv").cik.dropna().astype(int))
    return ex


# ---------- 1–3. the list ----------
def build_list() -> pd.DataFrame:
    size = dl.size_table()
    pre = size[(size.max_float >= FLOAT_MIN) | (size.max_float.isna() & (size.max_revenue >= REV_FALLBACK))]
    pre = pre[~pre.index.isin(_excluded_ciks())]
    log(f"size pre-filter (float ≥ $7B, or no float and revenue ≥ $3.5B), not in any existing list: {len(pre)}")
    tl = dl.tiingo_listings()
    live = sec.ticker_map()
    survivor_syms = set(sealed.candidates().symbol)
    rows, n_sic = [], 0
    for n, (cik, c) in enumerate(pre.iterrows(), 1):
        if n % 250 == 0:
            log(f"  {n}/{len(pre)} checked, {n_sic} non-tech SIC, {len(rows)} kept")
        sub = sec.fetch(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", f"sub_{int(cik)}",
                        max_age_hours=dl.MONTH)
        if not sub:
            continue
        sic = int(sub.get("sic") or 0)
        if not sic_ok(sic):
            continue
        n_sic += 1
        f = dl._filings(sub)
        per = f[f.form.isin(dl.PERIODIC)]
        if per.empty:
            continue
        last = per.filingDate.max()
        if not (dl.START <= last < dl.END):
            continue
        if per.iloc[0].form in dl.ANNUAL - {"10-K", "10-KT", "10-K405"} and (f[f.form == "6-K"].filingDate >= dl.END).any():
            continue
        first = dl._first_periodic(sub, f)
        cands = dl._ticker_candidates(int(cik), sub, f)
        v = dl.validate(cands, first, last, tl)
        if v["confidence"] == "none":
            extra = [c2 for c2 in dl.cover_symbol(int(cik), f) if c2[0] not in {t for t, _ in cands}]
            if extra:
                cands += extra
                v = dl.validate(cands, first, last, tl)
        reason, evidence = dl._reason(f, last)
        successor = bool(v.get("ticker") and v["ticker"] in live and live[v["ticker"]]["cik"] != cik
                         and v.get("tiingo_end") and v["tiingo_end"] >= date(2026, 12, 1))
        still_trading = bool(not successor and v.get("tiingo_end") and v["tiingo_end"] >= date(2026, 12, 1))
        rows.append({"cik": int(cik), "name": sub.get("name"), "sic": sic, "sic_add_back": sic in ADD_BACK,
                     "sic_description": sub.get("sicDescription"), "state": sub.get("stateOfIncorporation"),
                     "first_periodic": first, "last_periodic": last, "last_form": per.iloc[0].form,
                     "max_float_usd": c.max_float, "max_float_date": c.max_float_date,
                     "max_revenue_usd": c.max_revenue, "max_assets_usd": c.max_assets,
                     "candidates": " ".join(f"{t}:{s}" for t, s in cands), **v,
                     "sec_exchanges": " ".join(x for x in sub.get("exchanges") or [] if x),
                     "form25_filed": bool(f.form.isin(["25-NSE", "25"]).any()),
                     "reason": reason, "reason_evidence": evidence.strip(), "successor_listed": successor,
                     "still_trading": still_trading,
                     "ticker_is_sealed_survivor": bool(v.get("ticker") in survivor_syms)})
    out = pd.DataFrame(rows)
    scale = out[["max_assets_usd", "max_revenue_usd"]].max(axis=1)
    bad = out.max_float_usd > FLOAT_TYPO_X * scale
    out["float_typo"] = bad
    out.loc[bad, ["max_float_usd", "max_float_date"]] = None
    out["plausible_10b"] = (out.max_float_usd >= FLOAT_MIN) | (out.max_float_usd.isna() & (out.max_revenue_usd >= REV_FALLBACK))
    out["exchange_listed"] = (out.tiingo_exchange.isin(dl.US_EXCHANGES) | out.form25_filed
                              | out.sec_exchanges.str.contains("NYSE|Nasdaq", case=False, na=False))
    out["size_rank_usd"] = out.max_float_usd.fillna(out.max_revenue_usd.fillna(0) * 2)
    out = out.sort_values("size_rank_usd", ascending=False)
    out.to_csv(LIST, index=False)
    log(f"non-tech SIC: {n_sic}; stopped filing 2012-01..2026-06: {len(out)} → {LIST}")
    return out


def target(d: pd.DataFrame | None = None) -> pd.DataFrame:
    """The companies the add-back is about: plausibly ≥ $10B, exchange-listed, really stopped trading."""
    d = pd.read_csv(LIST, dtype={"ticker": str}) if d is None else d.copy()
    d["segment"] = d.cik.isin(SEGMENTS)
    for cik, (t, a, b) in SEGMENTS.items():
        d.loc[d.cik == cik, ["ticker", "confidence", "reused", "successor_listed", "still_trading"]] = [t, "high", False,
                                                                                                    False, False]
    for cik, t in TICKER_OVERRIDE.items():
        d.loc[d.cik == cik, ["ticker", "confidence", "reused"]] = [t, "high", False]
    d = d[~d.cik.isin(EXCLUDE) & ~d.cik.isin(PREDECESSORS.values())]
    d["float_based"] = d.max_float_usd.notna() | ~d.last_form.str.startswith(("20-F", "40-F"))
    return d[d.plausible_10b.astype(bool) & d.exchange_listed.astype(bool) & ~d.successor_listed.astype(bool)
             & ~d.still_trading.astype(bool)]


def queue(st: dict) -> pd.DataFrame:
    d = target()
    d = d[d.confidence.isin(["high", "medium"]) & ~d.reused.fillna(False).astype(bool)]
    # delisted_panel.selected drops 'warning' series of medium confidence (listing runs > 15 months past the last
    # report): don't spend quota on them
    gap = (pd.to_datetime(d.tiingo_end) - pd.to_datetime(d.last_periodic)).dt.days
    d = d[d.segment | (d.confidence == "high") | (gap <= 460)]
    d = d.assign(_h=d.confidence == "high").sort_values(["_h", "size_rank_usd"], ascending=False)
    # foreign filers sized only by 2x revenue (no float figure; a weak market-cap proxy) go after everyone else
    d = d.drop_duplicates("ticker").sort_values(["float_based", "size_rank_usd"], ascending=False)
    tried = set(st.get("sealed_done", {})) | {t for t, v in st.get("sealed_failed", {}).items() if v.get("final")}
    d = d[~d.ticker.isin(tried)]
    # a price file of the same name from the tech set means a different company: never overwrite it
    clash = set(st["done"]) | set(st["failed"])
    return d[~d.ticker.isin(clash)]


# ---------- 4. prices ----------
def fetch(max_new: int = 65):
    if th.PIDFILE.exists():
        try:
            os.kill(int(th.PIDFILE.read_text()), 0)
            sys.exit(f"a Tiingo download is already running (pid {th.PIDFILE.read_text().strip()})")
        except (ProcessLookupError, ValueError):
            pass
    th.PIDFILE.write_text(str(os.getpid()))
    th.PRICES.mkdir(parents=True, exist_ok=True)
    key = secret("TIINGO_API_KEY")
    st = th.load_state()
    st.setdefault("sealed_done", {})
    st.setdefault("sealed_failed", {})
    n = 0
    try:
        while n < max_new:
            q = queue(st)
            if q.empty:
                log("queue empty")
                return
            if not th._wait_for_quota(st):
                log(f"monthly symbol cap ({th.MAX_SYMBOLS_PER_MONTH}) reached; {len(q)} left; stopping")
                return
            row = q.iloc[0]
            t = row.ticker
            status, df = th.fetch_one(t, key, st)
            if status == "ok":
                chk = th.check_dates(df, row)
                if chk.startswith("mismatch"):
                    (th.PRICES / "_rejected").mkdir(exist_ok=True)
                    df.to_csv(th.PRICES / "_rejected" / f"{t}.csv", index=False)
                else:
                    df.to_csv(th.PRICES / f"{t}.csv", index=False)
                st["sealed_done"][t] = {"cik": int(row.cik), "name": row["name"], "rows": len(df), "first": df.date.min(),
                                        "last": df.date.max(), "fetched": date.today(), "check": chk}
                st["sealed_failed"].pop(t, None)
                log(f"{t:6s} ok  {len(df):5d} rows {df.date.min()}..{df.date.max()}  {row['name'][:40]}  [{chk}]")
            else:
                f = st["sealed_failed"].setdefault(t, {"attempts": 0})
                f.update(attempts=f["attempts"] + 1, last_error=status, when=datetime.now().isoformat(timespec="seconds"),
                         cik=int(row.cik), name=row["name"])
                f["final"] = status in ("empty", "http 404") or f["attempts"] >= 3
                log(f"{t:6s} FAIL {status}  {row['name'][:40]}")
                if status.startswith("rate limited"):
                    th.save_state(st)
                    log("Tiingo returned 429: stopping (rerun later)")
                    return
            th.save_state(st)
            n += 1
            th.time.sleep(3)
    finally:
        th.PIDFILE.unlink(missing_ok=True)
        log(f"fetched {n} symbols this run; month total {st['months'].get(date.today().strftime('%Y-%m'), 0)}")


# ---------- 5. panel rows ----------
def selected() -> pd.DataFrame:
    """delisted_panel.selected's rules, on this list and the sealed_done state."""
    d = target()
    st = th.load_state().get("sealed_done", {})
    d = d[d.ticker.isin(st)].copy()
    d["check"] = d.ticker.map(lambda t: st[t]["check"])
    d.loc[d.segment & ~d.check.str.startswith("mismatch"), "check"] = "ok (segment)"   # cut by SEGMENTS dates instead
    keep = (d.check.str.startswith(("ok", "warning")) & (d.reused != True) & ~d.successor_listed.fillna(False)
            & ~d.still_trading.fillna(False))
    keep &= ~d.cik.isin(sealed.candidates().cik) & ~d.ticker.isin(sealed.candidates().symbol)
    keep &= ~(d.check.str.startswith("warning") & (d.confidence != "high"))
    d = d[keep]
    return d[d.segment | ~d.ticker.duplicated()]


def company_facts(cik: int) -> dict | None:
    """sec.company_facts with the predecessor's facts merged in (predecessor first), for PREDECESSORS."""
    f = _company_facts(int(cik))
    old = PREDECESSORS.get(int(cik))
    if not old:
        return f
    g = _company_facts(old) or {}
    out = {"facts": {}}
    for src in (g, f or {}):
        for ns, tags in src.get("facts", {}).items():
            for t, node in tags.items():
                o = out["facts"].setdefault(ns, {}).setdefault(t, {"units": {}})
                for u, vals in node["units"].items():
                    o["units"].setdefault(u, []).extend(vals)
    return out


_company_facts = sec.company_facts


def _fund_worker(args):
    sec.company_facts = company_facts      # panel.fundamentals_block reads facts through sec.company_facts
    return panel._fund_worker(args)


def sic_labels(d: pd.DataFrame) -> pd.DataFrame:
    """Most common Yahoo industry and sector among today's sealed survivors with the same 4-, 3- or 2-digit SIC."""
    u = _survivor_sics()
    u = u[u.sic > 0]
    out = {}
    for col in ["industry", "sector"]:
        maps = [u.assign(k=u.sic // div).groupby("k")[col].agg(lambda s: s.mode().iloc[0]) for div in (1, 10, 100)]

        def lab(s, maps=maps):
            for div, m in zip((1, 10, 100), maps):
                if s // div in m.index:
                    return m[s // div]
            return "Unknown"
        out[col] = d.sic.astype(int).map(lab)
    return pd.DataFrame(out, index=d.index)


def build_panel(workers: int = 6) -> pd.DataFrame:
    d = selected()
    d[["industry", "sector"]] = sic_labels(d)
    px_all = pd.read_pickle(S / "yahoo_prices.pkl")
    spy = px_all["Adj Close"]["SPY"].dropna()
    del px_all
    blocks, short = [], []
    for row in d.itertuples():
        p = dp.load_prices(row)
        if row.segment:
            _, a, b = SEGMENTS[int(row.cik)]
            p = p.loc[pd.Timestamp(a) if a else None: pd.Timestamp(b) if b else None]
        if len(p) < 260:
            short.append(row.ticker)
            continue
        sym = f"{row.ticker}.DL" if (d.ticker == row.ticker).sum() == 1 else f"{row.ticker}-{int(row.cik)}.DL"
        px = pd.concat({"Adj Close": p.adjClose, "Close": p.close, "Volume": p.volume,
                        "Stock Splits": pd.Series(0.0, p.index)}, axis=1)
        px.columns = pd.MultiIndex.from_tuples([(c, sym) for c in px.columns])
        sh = panel.history.shares_history(sec.trim(company_facts(int(row.cik)) or {}))
        if int(row.cik) in ADR_RATIO:
            sh = sh / ADR_RATIO[int(row.cik)]
        b = panel.price_block(sym, px, spy, sh)
        if b.empty:
            short.append(row.ticker)
            continue
        reason = row.reason
        if row.segment:   # the CIK's filings ran on after this series ended: reason from the forms near the series end
            f = dl._filings(sec.fetch(f"https://data.sec.gov/submissions/CIK{int(row.cik):010d}.json",
                                      f"sub_{int(row.cik)}", max_age_hours=dl.MONTH))
            reason = dl._reason(f, p.index[-1].date())[0]
        b = dp._exit_adjust(b, p.adjClose, spy, reason in dp.BAD_EXITS)
        b["cik"], b["industry"], b["sector"] = int(row.cik), row.industry, row.sector
        b["delisted"], b["exit_reason"] = True, reason
        for a_, z_ in BAD_SHARE_UNITS.get(int(row.cik), []):
            bad = (b.month >= a_) & (b.month <= z_)
            b.loc[bad, ["mcap", "mcap_peak_12m"]] = np.nan
        blocks.append(b)
    log(f"price blocks: {len(blocks)} companies; too short / no rows: {short}")
    pp = pd.concat(blocks, ignore_index=True)
    first = dict(zip(d.cik.astype(int), d.first_periodic))
    allrows = pd.read_csv(LIST)
    for new, old in PREDECESSORS.items():          # listing date = the predecessor's (as sealed._first_periodic does)
        fp = allrows.loc[allrows.cik == old, "first_periodic"]
        if new in first and len(fp):
            first[new] = min(str(first[new]), str(fp.iloc[0]))
    with ProcessPoolExecutor(workers) as ex:
        fund = pd.concat(ex.map(_fund_worker, [(int(c), {}, first.get(int(c))) for c in pp.cik.unique()]), ignore_index=True)
    if "error" in fund:
        log(f"fundamentals errors: {fund.dropna(subset=['error'])[['cik', 'error']].to_dict('records')}")
    out = pp.merge(fund.drop(columns=[x for x in ["error"] if x in fund]), on=["cik", "month"], how="left")
    if "d_dil_3y_pa" in out and np.iscomplexobj(out.d_dil_3y_pa):
        v = out.d_dil_3y_pa
        out["d_dil_3y_pa"] = np.where(np.imag(v) == 0, np.real(v), np.nan).astype(float)
    # implausible share basis (delisted_panel.combined's guard): median market cap > 20× the largest public float
    ratio = out.groupby("cik").mcap.median() / d.set_index("cik").max_float_usd.reindex(out.cik.unique())
    drop = ratio[ratio > 20].index
    if len(drop):
        log(f"dropped for implausible share basis: {sorted(d[d.cik.isin(drop)].ticker)}")
    out = out[~out.cik.isin(drop)]
    out.to_pickle(S / "panel_delisted_nontech.pkl")
    full = sealed.combine(out)
    log(f"panel_sealed.pkl: {full.shape[0]} rows, {full.symbol.nunique()} companies "
        f"({int(full.delisted.sum())} rows from {full[full.delisted].symbol.nunique()} that stopped trading)")
    return full


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "fetch", "panel"])
    ap.add_argument("--max", type=int, default=65)
    a = ap.parse_args()
    if a.cmd == "list":
        build_list()
    elif a.cmd == "fetch":
        fetch(a.max)
    else:
        build_panel()
