"""Sealed test set for the methodology tournament (research/3.6_tournament_protocol.md, stage 4).

Same monthly point-in-time panel as cache/history/panel.pkl, built with the same code (panel.price_block,
panel.fundamentals_block, panel.fix_market_caps, delisted_panel.clean_mcap), but for US-listed NON-tech companies:
every Yahoo industry in Industrials, Healthcare, Consumer Cyclical, Consumer Defensive, Basic Materials, Energy and
Communication Services, minus the tech industries in config.toml [universe].industries. Financial Services, Real
Estate, Utilities (different accounting) and Technology are excluded entirely.

Outputs in cache/history/sealed/: candidates.csv, yahoo_prices.pkl, panel_fundamentals.pkl, panel_prices.pkl,
panel_sealed.pkl. Only evaluate.sealed_check() may look at outcomes in panel_sealed.pkl.

Survivors only for now (companies still listed today). Companies that stopped trading can be merged later with
`combine(delisted_block)`: build their rows with delisted_panel's method (Tiingo prices, exit rule) and pass them in.
"""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import yfinance as yf
import yfinance.const as yc

from . import delisted_panel, history, panel, sec, universe
from .settings import CACHE, config

H = CACHE / "history"
S = H / "sealed"
S.mkdir(parents=True, exist_ok=True)
SECTORS = ["Industrials", "Healthcare", "Consumer Cyclical", "Consumer Defensive", "Basic Materials", "Energy",
           "Communication Services"]
EXCLUDED_SECTORS = ["Technology", "Financial Services", "Real Estate", "Utilities"]
MIN_MCAP = 3e8
START = history.START

# Companies whose SEC CIK changed in a holding-company reorganisation, redomicile or MLP conversion while the ticker
# continued: new CIK -> predecessor CIK (found by name in the SEC's cik-lookup-data.txt; accepted only when the
# predecessor's XBRL filings run up to the new CIK's first filing). Facts of both are merged (predecessor first), so
# history before the reorganisation is visible as filed. Rejected: ATS (name match was a different 2011 filer);
# SUPN (both CIKs still file, entity link unclear). Mergers (SW, SKYD, TKO, PRMB) are not linked.
PREDECESSORS = {
    2115436: 34088,     # XOM  ExxonMobil Holdings <- Exxon Mobil Corp
    2134688: 96021,     # SYY  Sysco Holdings <- Sysco Corp
    2011641: 1832433,   # FERG Ferguson Enterprises <- Ferguson plc
    1973832: 1067428,   # AU   AngloGold Ashanti plc <- AngloGold Ashanti Ltd
    2074176: 1602065,   # VNOM Viper Energy Inc <- Viper Energy Partners
    1996862: 1144519,   # BG   Bunge Global SA <- Bunge Ltd
    2126198: 1575828,   # XPRO Expro Ltd <- Expro Group Holdings
    1999001: 701374,    # FUN  Six Flags Entertainment Corp <- Cedar Fair (ticker FUN continued)
    2104052: 45876,     # NVRI Enviri Corp <- Enviri/Harsco
    1958086: 1000229,   # CLB  Core Laboratories Inc <- Core Laboratories NV
    1971213: 912752,    # SBGI Sinclair Inc <- Sinclair Broadcast Group
    2013745: 1340122,   # CLMT Calumet Inc <- Calumet Specialty Products Partners
    2152859: 1581804,   # NVGS Navigator Gas plc <- Navigator Holdings
}
_company_facts = sec.company_facts


def company_facts(cik: int) -> dict | None:
    """SEC company facts, with the predecessor CIK's facts merged in where PREDECESSORS lists one."""
    f = _company_facts(int(cik))
    old = PREDECESSORS.get(int(cik))
    if not old:
        return f
    g = _company_facts(old) or {}
    out = {"facts": {}}
    for src in (g, f or {}):          # predecessor first: for a period reported by both, the earlier filing is kept
        for ns, tags in src.get("facts", {}).items():
            for t, node in tags.items():
                o = out["facts"].setdefault(ns, {}).setdefault(t, {"units": {}})
                for u, vals in node["units"].items():
                    o["units"].setdefault(u, []).extend(vals)
    return out


def _first_periodic(cik: int) -> str | None:
    dates = []
    for k in [cik] + ([PREDECESSORS[cik]] if cik in PREDECESSORS else []):
        sub = sec.submissions(int(k)) or {}
        if sub.get("filings", {}).get("files"):
            return None                 # long filing history: not a recent listing
        rec = pd.DataFrame(sub.get("filings", {}).get("recent", {}))
        per = rec[rec.form.isin(["10-Q", "10-K", "20-F", "40-F"])] if not rec.empty else rec
        if not per.empty:
            dates.append(per.filingDate.min())
    return min(dates) if dates else None


def _fund_worker(args):
    sec.company_facts = company_facts   # panel.fundamentals_block reads facts through sec.company_facts
    return panel._fund_worker(args)


def industries() -> list[tuple[str, str]]:
    """(sector, industry) pairs from yfinance's screener value list, tech industries removed."""
    tech = set(config()["universe"]["industries"])
    ind = yc.EQUITY_SCREENER_EQ_MAP["industry"]
    return [(s, i) for s in SECTORS for i in sorted(ind[s]) if i not in tech]


def candidates(min_mcap: float = MIN_MCAP) -> pd.DataFrame:
    """Exchange-listed non-tech companies above min_mcap today, mapped to SEC CIKs, one line per company."""
    path = S / "candidates.csv"
    if path.exists():
        return pd.read_csv(path, keep_default_na=False, na_values=[""])
    rows = []
    for sector, ind in industries():
        r = universe.screen(ind, min_mcap)
        for x in r:
            x["sector"] = sector
        rows += r
        print(f"screen {sector} / {ind}: {len(r)}", flush=True)
        time.sleep(0.5)
    d = pd.DataFrame(rows).drop_duplicates("symbol")
    d.to_csv(S / "candidates_raw.csv", index=False)
    d = d[~d.exchange.fillna("").str.contains("OTC|Other OTC|Pink", case=False)]
    d = d[~d.symbol.str.contains(r"-P[A-Z]?$")]      # preferred shares (SEC share count is the common's)
    d = d[d.symbol != "AIRTP"]                        # Air T trust preferred (no market cap)
    tm = sec.ticker_map()
    d["cik"] = d.symbol.map(lambda s: (tm.get(s.replace("-", ".").upper()) or tm.get(s.upper()) or {}).get("cik"))
    d = d.dropna(subset=["cik"])
    d["cik"] = d.cik.astype(int)
    # keep the sets disjoint from the tech panel
    tech = pd.read_csv(H / "listed_candidates.csv", keep_default_na=False, na_values=[""])
    d = d[~d.cik.isin(tech.cik) & ~d.symbol.isin(tech.symbol)]
    # one symbol per company (most-traded share class; drops preferreds/second classes sharing the CIK)
    d["avg_dollar_volume"] = d.avg_vol_3m * d.price
    d = d.sort_values("avg_dollar_volume", ascending=False).drop_duplicates("cik")
    d = d.sort_values("market_cap", ascending=False).reset_index(drop=True)
    d.to_csv(path, index=False)
    return d


def download_prices(symbols: list[str]) -> pd.DataFrame:
    """Same as history.download_prices (Yahoo daily since 2011, Close/Adj Close/Volume/Stock Splits), own path,
    with a second pass for symbols that came back empty."""
    path = S / "yahoo_prices.pkl"
    if path.exists():
        return pd.read_pickle(path)

    def get(chunk):
        for attempt in range(5):
            try:
                df = yf.download(chunk, start=START, auto_adjust=False, actions=True, progress=False,
                                 threads=True, group_by="column")
                if not df.empty:
                    return df
            except Exception:
                pass
            time.sleep(2 ** attempt)
        print(f"price chunk failed: {chunk[:3]}... ({len(chunk)})", flush=True)
        return None

    frames = []
    for i in range(0, len(symbols), 100):
        f = get(symbols[i:i + 100])
        if f is not None:
            frames.append(f)
        print(f"prices {min(i + 100, len(symbols))}/{len(symbols)}", flush=True)
        time.sleep(1.5)
    px = pd.concat(frames, axis=1)
    px = px.loc[:, ~px.columns.duplicated()]
    have = px["Adj Close"].notna().any() if "Adj Close" in px else pd.Series(dtype=bool)
    missing = [s for s in symbols if s not in have.index or not have.get(s, False)]
    if missing:
        print(f"retrying {len(missing)} empty symbols", flush=True)
        time.sleep(5)
        for i in range(0, len(missing), 25):
            f = get(missing[i:i + 25])
            if f is not None:
                if not isinstance(f.columns, pd.MultiIndex):   # single symbol
                    f.columns = pd.MultiIndex.from_product([f.columns, missing[i:i + 25]])
                px = px.drop(columns=[c for c in px.columns if c[1] in set(missing[i:i + 25])], errors="ignore")
                px = pd.concat([px, f], axis=1)
            time.sleep(1.5)
    px = px.sort_index(axis=1)
    px.to_pickle(path)
    return px


def build(workers: int = 6) -> pd.DataFrame:
    c = candidates()
    print(f"candidates: {len(c)}", flush=True)
    px = download_prices(sorted(set(c.symbol) | {"SPY", "RSP"}))
    spy = px["Adj Close"]["SPY"].dropna()
    cs = c.set_index("symbol")
    if (S / "panel_fundamentals.pkl").exists() and (S / "panel_prices.pkl").exists():   # resume after a crash
        fund, pp = pd.read_pickle(S / "panel_fundamentals.pkl"), pd.read_pickle(S / "panel_prices.pkl")
    else:
        fund, pp = _fund_and_prices(c, px, spy, workers)
    out = pp.merge(fund.drop(columns=[x for x in ["error"] if x in fund]), on=["cik", "month"], how="left")
    # fix_market_caps runs groupby.last() over every column, which fails on this panel's mixed-type object columns;
    # apply it to the columns it reads and copy its outputs back (same result)
    slim = panel.fix_market_caps(out[["symbol", "month", "mcap", "mcap_peak_12m", "price_split_adj"]],
                                 cs.market_cap, cs.price)
    for col in ["mcap", "mcap_peak_12m", "mcap_scaled"]:
        out[col] = slim[col].values
    if "d_dil_3y_pa" in out and np.iscomplexobj(out.d_dil_3y_pa):   # fractional power of a negative share ratio
        v = out.d_dil_3y_pa
        out["d_dil_3y_pa"] = np.where(np.imag(v) == 0, np.real(v), np.nan).astype(float)
    out["delisted"] = False
    out.to_pickle(S / "panel_sealed_survivors.pkl")
    full = combine()
    print(f"panel: {full.shape}", flush=True)
    return full


def _fund_and_prices(c, px, spy, workers, save=True):
    cs = c.set_index("symbol")
    first, n = {}, 0
    for cik in c.cik.unique():                     # SEC facts first (paced by sec.fetch, sequential)
        company_facts(int(cik))
        first[int(cik)] = _first_periodic(int(cik))
        n += 1
        if n % 100 == 0:
            print(f"sec {n}/{c.cik.nunique()}", flush=True)
    splits = {}
    for s, cik in c[["symbol", "cik"]].values:
        sp = px["Stock Splits"][s].dropna() if s in px["Stock Splits"] else pd.Series(dtype=float)
        splits[int(cik)] = {str(k.date()): float(v) for k, v in sp[sp > 0].items()}
    print("fundamentals...", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        fund = pd.concat(ex.map(_fund_worker, [(int(k), splits.get(int(k), {}), first.get(int(k)))
                                                     for k in c.cik.unique()], chunksize=4), ignore_index=True)
    if save:
        fund.to_pickle(S / "panel_fundamentals.pkl")
    if save and "error" in fund:
        err = fund.dropna(subset=["error"])
        err[["cik", "error"]].to_csv(S / "fundamentals_errors.csv", index=False)
        print(f"fundamentals errors: {len(err)}", flush=True)
    print("prices block...", flush=True)
    blocks = []
    for s, cik in c[["symbol", "cik"]].values:
        if s not in px["Adj Close"]:
            continue
        sh = history.shares_history(sec.trim(company_facts(int(cik)) or {}))
        b = panel.price_block(s, px, spy, sh)
        if not b.empty:
            b["cik"] = int(cik)
            b["industry"] = cs.industry.get(s)
            b["sector"] = cs.sector.get(s)
            blocks.append(b)
    pp = pd.concat(blocks, ignore_index=True)
    if save:
        pp.to_pickle(S / "panel_prices.pkl")
    return fund, pp


def patch_predecessors() -> None:
    """Recompute fundamentals and price rows for the PREDECESSORS companies only, in the saved intermediate files."""
    c = candidates()
    c = c[c.cik.isin(PREDECESSORS)]
    px = download_prices(["SPY"])            # cached file: all symbols
    spy = px["Adj Close"]["SPY"].dropna()
    fund_all, pp_all = pd.read_pickle(S / "panel_fundamentals.pkl"), pd.read_pickle(S / "panel_prices.pkl")
    fund, pp = _fund_and_prices(c, px, spy, workers=4, save=False)
    fund_all = pd.concat([fund_all[~fund_all.cik.isin(c.cik)], fund], ignore_index=True)
    pp_all = pd.concat([pp_all[~pp_all.cik.isin(c.cik)], pp], ignore_index=True)
    fund_all.to_pickle(S / "panel_fundamentals.pkl")
    pp_all.to_pickle(S / "panel_prices.pkl")


def combine(delisted_block: pd.DataFrame | None = None) -> pd.DataFrame:
    """Survivors (+ optional companies that stopped trading, built like delisted_panel.build with delisted=True),
    market-cap spikes cleaned, written to panel_sealed.pkl (what evaluate.sealed_check reads)."""
    a = pd.read_pickle(S / "panel_sealed_survivors.pkl")
    parts = [a] if delisted_block is None else [a, delisted_block.assign(delisted=True)]
    full = delisted_panel.clean_mcap(pd.concat(parts, ignore_index=True, sort=False))
    full.to_pickle(S / "panel_sealed.pkl")
    return full


if __name__ == "__main__":
    import sys
    if "--patch-predecessors" in sys.argv:
        patch_predecessors()
    build()
