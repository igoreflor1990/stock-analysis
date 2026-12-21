"""Add companies that stopped trading (2012–2026) to the validation panel (step 3.5; fixes survivorship bias).

Prices: Tiingo free (pipeline/tiingo_history.py), raw close + split/dividend-adjusted close.
Fundamentals: SEC as filed, same code as listed companies (panel.fundamentals_block).
Rules (stated in research/3.5_validation_protocol.md):
- Kept: Tiingo date check 'ok' or 'warning'; ticker not reused; no listed successor; not still trading.
- 'warning' series (listing runs > 15 months past the last SEC report: possibly another company's prices) are cut
  6 months after the last periodic report. All series lose trailing padding rows (no volume or unchanged price).
- Exit: after the last trading day the position is assumed sold at the last price and held in SPY for the rest of the
  window, so forward excess returns cover the full horizon. Bankruptcies and unexplained delistings take a further
  −30% on exit (the average delisting loss for performance-related delistings, Shumway 1997, J. Finance 52(1));
  acquisitions and take-privates exit at the last price (≈ deal price).
- Industry: the most common Yahoo industry among today's universe companies with the same SIC code (else same
  3-digit SIC, else 'Unknown').
"""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
import pandas as pd

from . import panel, sec
from .settings import CACHE

H = CACHE / "history"
PERF_DELIST = 0.30
BAD_EXITS = ("bankruptcy", "delisted (reason not identified)", "stopped filing (reason not identified)")


def selected() -> pd.DataFrame:
    d = pd.read_csv(H / "delisted.csv", dtype={"ticker": str})
    st = json.load(open(H / "tiingo_state.json"))["done"]
    d = d[d.ticker.isin(st)]
    d["check"] = d.ticker.map(lambda t: st[t]["check"])
    keep = (d.check.str.startswith(("ok", "warning")) & (d.reused != True) & ~d.successor_listed.fillna(False)
            & ~d.still_trading.fillna(False))
    listed = pd.read_csv(H / "listed_candidates.csv", keep_default_na=False, na_values=[""])
    keep &= ~d.cik.isin(listed.cik) & ~d.ticker.isin(listed.symbol)
    keep &= ~(d.check.str.startswith("warning") & (d.confidence != "high"))   # may join two companies' prices
    return d[keep].drop_duplicates("ticker")


def industry_map(d: pd.DataFrame) -> pd.Series:
    u = pd.read_csv(CACHE / "universe_sic.csv").dropna(subset=["sic", "industry"])
    u["sic"] = u.sic.astype(int)
    by4 = u.groupby("sic").industry.agg(lambda s: s.mode().iloc[0])
    by3 = u.assign(s3=u.sic // 10).groupby("s3").industry.agg(lambda s: s.mode().iloc[0])
    return d.sic.astype(int).map(lambda s: by4.get(s, by3.get(s // 10, "Unknown")))


def load_prices(row) -> pd.DataFrame:
    p = pd.read_csv(H / "prices" / f"{row.ticker}.csv", parse_dates=["date"]).set_index("date").sort_index()
    p.index = p.index.tz_localize(None)
    if str(row.check).startswith("warning"):
        p = p.loc[: pd.Timestamp(row.last_periodic) + pd.Timedelta(days=183)]
    stale = (p.volume.fillna(0) <= 1) | (p.close.diff() == 0)
    while len(p) and stale.iloc[-1]:          # trailing padding
        p, stale = p.iloc[:-1], stale.iloc[:-1]
    return p


def _exit_adjust(b: pd.DataFrame, adj: pd.Series, spy: pd.Series, bad: bool) -> pd.DataFrame:
    """Forward returns for windows that run past the last trading day: stock to exit, then SPY to window end."""
    last_d = adj.index[-1]
    if last_d >= pd.Timestamp("2026-12-01"):
        return b
    spy_full = spy.dropna()
    for n, h in [("6m", 126), ("12m", 252), ("24m", 504)]:
        for k, r in b.iterrows():
            i = spy_full.index.searchsorted(r.date)
            j = i + h
            if j >= len(spy_full) or spy_full.index[min(j, len(spy_full) - 1)] <= last_d:
                continue  # window ends before the exit (normal row) or beyond today's data
            to_exit = adj.iloc[-1] / r.price * ((1 - PERF_DELIST) if bad else 1.0)
            after = spy_full.iloc[j] / spy_full.loc[:last_d].iloc[-1]
            b.loc[k, f"fwd_{n}"] = to_exit * after - 1
            b.loc[k, f"fwd_{n}_spy"] = spy_full.iloc[j] / spy_full.iloc[i] - 1
            b.loc[k, f"fwd_{n}_ended"] = True
    return b


def _fund(args):
    return panel._fund_worker(args)


def build(workers: int = 6) -> pd.DataFrame:
    d = selected()
    d["industry"] = industry_map(d)
    yp = pd.read_pickle(H / "yahoo_prices.pkl")
    spy = yp["Adj Close"]["SPY"].dropna()
    blocks = []
    for row in d.itertuples():
        p = load_prices(row)
        if len(p) < 260:
            continue
        sym = f"{row.ticker}.DL"     # distinct from any listed symbol
        px = pd.concat({"Adj Close": p.adjClose, "Close": p.close, "Volume": p.volume,
                        "Stock Splits": pd.Series(0.0, p.index)}, axis=1)
        px.columns = pd.MultiIndex.from_tuples([(c, sym) for c in px.columns])
        sec.company_facts(int(row.cik))
        sh = panel.history.shares_history(sec.trim(sec.company_facts(int(row.cik)) or {}))
        b = panel.price_block(sym, px, spy, sh)       # Close is the raw close here (no split back-out needed)
        if b.empty:
            continue
        b = _exit_adjust(b, p.adjClose, spy, row.reason in BAD_EXITS)
        b["cik"], b["industry"], b["delisted"], b["exit_reason"] = int(row.cik), row.industry, True, row.reason
        blocks.append(b)
    pp = pd.concat(blocks, ignore_index=True)
    first = dict(zip(d.cik.astype(int), d.first_periodic))
    with ProcessPoolExecutor(workers) as ex:
        fund = pd.concat(ex.map(_fund, [(int(c), {}, first.get(int(c))) for c in pp.cik.unique()]), ignore_index=True)
    out = pp.merge(fund.drop(columns=[x for x in ["error"] if x in fund]), on=["cik", "month"], how="left")
    out.to_pickle(H / "panel_delisted.pkl")
    return out


def clean_mcap(p: pd.DataFrame, window: int = 7, limit: float = 2.5) -> pd.DataFrame:
    """Remove market-cap spikes and dips from share-count unit errors or share counts not yet updated after a split.

    A month's market cap is dropped (NaN, so never eligible that month) when it is more than `limit`× above or below
    the company's trailing 7-month median (this month and the 6 before), or its implied share count is more than 4× the company's
    median so far (persistent unit errors); the 12-month peak is then recomputed from the cleaned monthly values.
    """
    p = p.sort_values(["symbol", "month"]).copy()
    med = p.groupby("symbol").mcap.transform(lambda s: s.rolling(window, min_periods=3).median())  # trailing: no later data (RT-audit)
    r = p.mcap / med
    sh = p.mcap / p.price_split_adj                       # implied share count
    infl = sh / sh.groupby(p.symbol).transform(lambda x: x.expanding(min_periods=1).median()) > 4  # median to date only   # persistent unit errors (e.g. STX 2015, ON 2012)
    bad = (r > limit) | (r < 1 / limit) | infl
    p["mcap_spike_removed"] = bad
    p.loc[bad, "mcap"] = np.nan
    p["mcap_peak_12m"] = p.groupby("symbol").mcap.transform(lambda s: s.rolling(12, min_periods=1).max())
    return p


def combined() -> pd.DataFrame:
    """Survivors panel + delisted panel, cleaned, written to panel_full.pkl (what evaluate.load reads when present)."""
    a = pd.read_pickle(H / "panel.pkl")
    a["delisted"] = False
    b = pd.read_pickle(H / "panel_delisted.pkl")
    sel = selected()
    b = b[b.cik.isin(sel.cik)]
    d = pd.read_csv(H / "delisted.csv").set_index("cik")
    ratio = b.groupby("cik").mcap.median() / d.max_float_usd.reindex(b.cik.unique())
    b = b[~b.cik.isin(ratio[ratio > 20].index)]   # implausible share basis (ADR ratio unknown)
    full = clean_mcap(pd.concat([a, b], ignore_index=True, sort=False))
    full.to_pickle(H / "panel_full.pkl")
    return full


if __name__ == "__main__":
    out = build()
    print(out.shape, out.symbol.nunique())
    f = combined()
    print(f.shape)


def daily_prices() -> pd.DataFrame:
    """Yahoo daily prices (survivors + SPY) plus the delisted companies' Tiingo prices as '<TICKER>.DL' columns.

    Same layout as yahoo_prices.pkl: MultiIndex columns (field, symbol), fields 'Adj Close', 'Close', 'Volume'.
    For .DL symbols 'Close' is the raw close. Cached to cache/history/daily_prices_full.pkl.
    """
    path = H / "daily_prices_full.pkl"
    if path.exists():
        return pd.read_pickle(path)
    yp = pd.read_pickle(H / "yahoo_prices.pkl")[["Adj Close", "Close", "Volume"]]
    keep = set(pd.read_pickle(H / "panel_full.pkl").symbol)
    cols = {}
    for row in selected().itertuples():
        sym = f"{row.ticker}.DL"
        if sym not in keep:
            continue
        p = load_prices(row)
        for fld, src in [("Adj Close", "adjClose"), ("Close", "close"), ("Volume", "volume")]:
            cols[(fld, sym)] = p[src]
    dl = pd.DataFrame(cols)
    out = pd.concat([yp, dl], axis=1).sort_index(axis=1)
    out.to_pickle(path)
    return out
