"""Resumable price downloader for delisted tech companies, Tiingo free plan (D-041, D-052).

Free-plan limits: 500 unique symbols per calendar month and 50 requests per hour. This script stays
under both with headroom (defaults: 40 requests/hour, 450 new symbols/month, leaving room for the
daily Yahoo cross-check of D-036 and manual tests), largest companies first, one request per symbol.

State: cache/history/tiingo_state.json (symbols done, failures, request times, monthly symbol count).
Prices: cache/history/prices/{TICKER}.csv with date, adjClose, adjVolume, close, volume.
The API key is sent in the Authorization header only; it is never printed or written.

Start / resume (safe to re-run; refuses to start a second copy):
  cd "<repo>" && PYTHONPATH=. nohup .venv/bin/python -u -m pipeline.tiingo_history run >> cache/logs/tiingo.log 2>&1 &
Progress:  PYTHONPATH=. .venv/bin/python -m pipeline.tiingo_history status
"""
import argparse
import json
import os
import sys
import time
from datetime import date, datetime

import pandas as pd
import requests

from .settings import CACHE, secret

HIST = CACHE / "history"
PRICES = HIST / "prices"
STATE = HIST / "tiingo_state.json"
PIDFILE = HIST / "tiingo.pid"
LIST = HIST / "delisted.csv"
URL = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
MAX_PER_HOUR = 40
MAX_SYMBOLS_PER_MONTH = 450
COLUMNS = ["date", "adjClose", "adjVolume", "close", "volume"]


def log(msg: str):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"done": {}, "failed": {}, "requests": [], "months": {}}


def save_state(st: dict):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1, default=str))
    tmp.replace(STATE)  # atomic: a crash never leaves a half-written state file


def queue(st: dict) -> pd.DataFrame:
    """Symbols still to fetch: validated tickers, plausibly ≥ $1B first, then by size; reorganisations skipped."""
    d = pd.read_csv(LIST)
    d = d[d.confidence.isin(["high", "medium"]) & ~d.successor_listed.astype(bool) & ~d.still_trading.astype(bool)
          & ~d.reused.fillna(False).astype(bool)]  # reused tickers return the newer listing's prices
    d = d.assign(_p=d.plausible_1b.astype(bool), _c=(d.confidence == "high"))
    d = d.sort_values(["_p", "_c", "size_rank_usd"], ascending=False).drop_duplicates("ticker")
    tried = set(st["done"]) | {t for t, v in st["failed"].items() if v.get("final")}
    return d[~d.ticker.isin(tried)]


def _wait_for_quota(st: dict) -> bool:
    """Sleep until a request is allowed. Returns False if the monthly symbol cap is reached (caller exits/sleeps)."""
    month = date.today().strftime("%Y-%m")
    if st["months"].get(month, 0) >= MAX_SYMBOLS_PER_MONTH:
        return False
    now = time.time()
    st["requests"] = [t for t in st["requests"] if now - t < 3600]
    if len(st["requests"]) >= MAX_PER_HOUR:
        pause = 3600 - (now - min(st["requests"])) + 5
        log(f"hourly cap ({MAX_PER_HOUR}) reached, sleeping {pause / 60:.0f} min")
        time.sleep(pause)
    return True


def fetch_one(ticker: str, key: str, st: dict) -> tuple[str, pd.DataFrame | None]:
    """One request. Returns (status, data). Counts the request and the symbol against the quotas."""
    st["requests"].append(time.time())
    month = date.today().strftime("%Y-%m")
    st["months"][month] = st["months"].get(month, 0) + 1
    save_state(st)
    try:
        r = requests.get(URL.format(ticker=ticker), params={"startDate": "2011-01-01", "format": "json"},
                         headers={"Authorization": f"Token {key}", "Content-Type": "application/json"}, timeout=60)
    except requests.RequestException as e:
        return f"network error {type(e).__name__}", None
    if r.status_code == 429:
        return "rate limited (429)", None
    if r.status_code != 200:
        return f"http {r.status_code}", None
    try:
        j = r.json()
    except ValueError:
        return "bad json", None
    if not isinstance(j, list) or not j:
        return "empty", None
    df = pd.DataFrame(j)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return "ok", df[[c for c in COLUMNS if c in df.columns]]


def check_dates(df: pd.DataFrame, row: pd.Series) -> str:
    """Does the price history line up with the company's SEC filing life? (catches reused tickers)"""
    last_px, first_px = df.date.max(), df.date.min()
    last_filing = date.fromisoformat(str(row.last_periodic))
    if first_px > last_filing:
        return "mismatch: prices start after the last SEC report (ticker reused?)"
    if (last_px - last_filing).days > 460:
        return "warning: prices continue >15 months after the last SEC report"
    return "ok"


def run(max_symbols: int | None = None, wait_month: bool = True):
    if PIDFILE.exists():
        try:
            os.kill(int(PIDFILE.read_text()), 0)
            sys.exit(f"already running (pid {PIDFILE.read_text().strip()})")
        except (ProcessLookupError, ValueError):
            pass  # stale pid file from a stopped run
    PIDFILE.write_text(str(os.getpid()))
    PRICES.mkdir(parents=True, exist_ok=True)
    key = secret("TIINGO_API_KEY")
    st = load_state()
    n = 0
    try:
        while True:
            q = queue(st)
            if q.empty:
                log("queue empty: all symbols attempted")
                return
            if not _wait_for_quota(st):
                if not wait_month:
                    log("monthly symbol cap reached; exiting")
                    return
                log(f"monthly symbol cap ({MAX_SYMBOLS_PER_MONTH}) reached; {len(q)} left; sleeping 6 h")
                time.sleep(6 * 3600)
                continue
            row = q.iloc[0]
            t = row.ticker
            status, df = fetch_one(t, key, st)
            if status == "ok":
                chk = check_dates(df, row)
                if chk.startswith("mismatch"):  # someone else's prices: keep aside, never in the study folder
                    (PRICES / "_rejected").mkdir(exist_ok=True)
                    df.to_csv(PRICES / "_rejected" / f"{t}.csv", index=False)
                else:
                    df.to_csv(PRICES / f"{t}.csv", index=False)
                st["done"][t] = {"cik": int(row.cik), "name": row["name"], "rows": len(df), "first": df.date.min(),
                                 "last": df.date.max(), "fetched": date.today(), "check": chk}
                st["failed"].pop(t, None)
                log(f"{t:6s} ok  {len(df):5d} rows {df.date.min()}..{df.date.max()}  {row['name'][:40]}  [{chk}]")
            else:
                f = st["failed"].setdefault(t, {"attempts": 0})
                f.update(attempts=f["attempts"] + 1, last_error=status, when=datetime.now().isoformat(timespec="seconds"),
                         cik=int(row.cik), name=row["name"])
                # "empty"/404 is final (Tiingo has no data); network errors and 429s are retried up to 3 times
                f["final"] = status in ("empty", "http 404") or f["attempts"] >= 3
                log(f"{t:6s} FAIL {status}  {row['name'][:40]}")
                if status.startswith("rate limited"):
                    log("Tiingo returned 429: pausing 1 hour")
                    save_state(st)
                    time.sleep(3600)
            save_state(st)
            n += 1
            if max_symbols and n >= max_symbols:
                return
            time.sleep(3)  # gentle pacing between requests
    finally:
        PIDFILE.unlink(missing_ok=True)


def status():
    st = load_state()
    q = queue(st) if LIST.exists() else pd.DataFrame()
    month = date.today().strftime("%Y-%m")
    recent = [t for t in st["requests"] if time.time() - t < 3600]
    checks = pd.Series([v.get("check", "") for v in st["done"].values()]).str.split(":").str[0].value_counts()
    print(f"done {len(st['done'])} | failed {len(st['failed'])} (final {sum(v.get('final', False) for v in st['failed'].values())})"
          f" | queued {len(q)} (plausibly ≥$1B: {int(q.plausible_1b.astype(bool).sum()) if len(q) else 0})")
    print(f"this month {st['months'].get(month, 0)}/{MAX_SYMBOLS_PER_MONTH} symbols | last hour {len(recent)}/{MAX_PER_HOUR} requests")
    print("date checks:", checks.to_dict())
    running = PIDFILE.exists()
    print("running:", f"pid {PIDFILE.read_text().strip()}" if running else "no")
    if len(q):
        print(f"months to finish at this cap: {len(q) / MAX_SYMBOLS_PER_MONTH:.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "status"])
    ap.add_argument("--max", type=int, default=None, help="stop after N symbols (testing)")
    ap.add_argument("--no-wait", action="store_true", help="exit instead of sleeping when the monthly cap is hit")
    a = ap.parse_args()
    run(a.max, not a.no_wait) if a.cmd == "run" else status()
