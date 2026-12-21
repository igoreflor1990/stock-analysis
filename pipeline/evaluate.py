"""Shared scoring for the validation study (research/3.5_validation_protocol.md). Every test uses these functions so
results are comparable and the held-out period stays untouched.

Signal months: development 2012-01 .. 2021-12; validation (walk-forward) 2022-01 .. 2023-12;
hold-out 2024-01 .. 2025-11 — only `final_check()` may read it, once, at the end of Phase 3.
Outcome: 12-month return minus the S&P 500 (SPY) over the same dates; 24-month and vs-universe as secondary.
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd

from .settings import CACHE

H = CACHE / "history"
PERIODS = {"dev": ("2012-01-01", "2021-12-31"), "val": ("2022-01-01", "2023-12-31"), "hold": ("2024-01-01", "2025-11-30")}
LOG = H / "variants_log.jsonl"


def load(period: str = "dev") -> pd.DataFrame:
    """Panel rows for one period ('dev', 'val' or 'dev+val'); the hold-out is refused here."""
    if "hold" in period:
        raise PermissionError("hold-out period is reserved for final_check()")
    full = H / "panel_full.pkl"   # survivors + companies that stopped trading (pipeline/delisted_panel.py)
    p = pd.read_pickle(full if full.exists() else H / "panel.pkl")
    lo = PERIODS["dev"][0]
    hi = PERIODS["val"][1] if "val" in period else PERIODS["dev"][1]
    if period == "val":
        lo = PERIODS["val"][0]
    p = p[(p.month >= lo) & (p.month <= hi)].copy()
    for h in ["6m", "12m", "24m"]:
        if f"fwd_{h}" in p:
            p[f"x_{h}"] = p[f"fwd_{h}"] - p[f"fwd_{h}_spy"]
    return p


def eligible(p: pd.DataFrame, peak_min: float = 2e9, now_min: float = 1e9, dv_min: float = 1e7) -> pd.DataFrame:
    """Universe membership as of each month (D-030 floors applied with that month's data)."""
    return p[(p.mcap_peak_12m >= peak_min) & (p.mcap >= now_min) & (p.dollar_vol_3m >= dv_min)]


def ic(p: pd.DataFrame, signal: str, outcome: str = "x_12m", min_n: int = 15) -> dict:
    """Monthly Spearman rank correlation between a signal and the outcome; mean, t-stat with overlap correction.

    Monthly 12-month outcomes overlap, so the t-stat uses the standard error of non-overlapping yearly averages
    (12 independent-ish blocks per decade), which is conservative.
    """
    rows = []
    for m, g in p.dropna(subset=[signal, outcome]).groupby("month"):
        if len(g) >= min_n:
            rows.append((m, g[signal].rank().corr(g[outcome].rank())))
    if not rows:
        return {"signal": signal, "months": 0}
    s = pd.Series(dict(rows))
    yearly = s.groupby(s.index.year).mean()
    t = yearly.mean() / (yearly.std(ddof=1) / np.sqrt(len(yearly))) if len(yearly) > 2 else np.nan
    return {"signal": signal, "outcome": outcome, "months": len(s), "mean_ic": round(float(s.mean()), 4),
            "t_yearly": round(float(t), 2), "share_positive_years": round(float((yearly > 0).mean()), 2),
            "by_year": {int(k): round(float(v), 3) for k, v in yearly.items()}}


def spread(p: pd.DataFrame, signal: str, outcome: str = "x_12m", q: int = 5, min_n: int = 15) -> dict:
    """Average outcome of each signal quintile (high signal = Q5), equal-weighted per month then averaged."""
    out = []
    for m, g in p.dropna(subset=[signal, outcome]).groupby("month"):
        if len(g) >= min_n:
            b = pd.qcut(g[signal].rank(method="first"), q, labels=False)
            out.append(g.groupby(b)[outcome].mean())
    if not out:
        return {}
    t = pd.concat(out, axis=1).mean(axis=1)
    hit = pd.concat(out, axis=1)
    return {"signal": signal, "quintile_mean": [round(float(x), 4) for x in t.values],
            "top_minus_bottom": round(float(t.iloc[-1] - t.iloc[0]), 4),
            "top_beats_bottom_share_of_months": round(float((hit.iloc[-1] > hit.iloc[0]).mean()), 2)}


def group_outcome(p: pd.DataFrame, mask: pd.Series, outcome: str = "x_12m") -> dict:
    """Outcome of a selected group vs everyone else, averaged by month; also the left tail (share losing > 30%)."""
    a = p[mask].groupby("month")[outcome].mean()
    b = p[~mask].groupby("month")[outcome].mean()
    j = pd.concat([a, b], axis=1, keys=["in", "out"]).dropna()
    sel = p[mask][outcome].dropna()
    return {"months": len(j), "n_obs": int(mask.sum()), "mean_in": round(float(j["in"].mean()), 4),
            "mean_out": round(float(j["out"].mean()), 4), "diff": round(float((j["in"] - j["out"]).mean()), 4),
            "median_in": round(float(sel.median()), 4) if len(sel) else None,
            "share_in_lose_30pct": round(float((sel < -0.30).mean()), 3) if len(sel) else None}


def log_variant(question: str, variant: str, period: str, result: dict, agent: str = "") -> None:
    """Every variant tried is logged (not only winners), so results can be judged against how many were tried."""
    with open(LOG, "a") as f:
        f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "agent": agent, "question": question,
                            "variant": variant, "period": period, "result": result}, default=str) + "\n")


def final_check(spec: str) -> pd.DataFrame:
    """The one-time hold-out read (2024-01 .. 2025-11 signal months), for the specification locked in DECISIONS.md.

    The first call records the spec in holdout_opened.json; later calls are allowed only with the identical spec
    (e.g. to rerun after a crash), so the hold-out can't be used to tune.
    """
    mark = H / "holdout_opened.json"
    if mark.exists():
        prev = json.loads(mark.read_text())
        if prev["spec"] != spec:
            raise PermissionError(f"hold-out already opened on {prev['opened']} for: {prev['spec']}")
    else:
        mark.write_text(json.dumps({"opened": datetime.now().isoformat(timespec="seconds"), "spec": spec}, indent=1))
    full = H / "panel_full.pkl"
    p = pd.read_pickle(full if full.exists() else H / "panel.pkl")
    lo, hi = PERIODS["hold"]
    p = p[(p.month >= lo) & (p.month <= hi)].copy()
    for h in ["6m", "12m", "24m"]:
        if f"fwd_{h}" in p:
            p[f"x_{h}"] = p[f"fwd_{h}"] - p[f"fwd_{h}_spy"]
    return p


def sealed_check(spec: str) -> pd.DataFrame:
    """The non-tech sealed test set (research/3.6_tournament_protocol.md). Opened once, for finalists whose exact
    specifications were written to DECISIONS.md first; later calls only with the identical spec text."""
    mark = H / "sealed" / "opened.json"
    if mark.exists():
        prev = json.loads(mark.read_text())
        if prev["spec"] != spec:
            raise PermissionError(f"sealed set already opened on {prev['opened']} for: {prev['spec'][:200]}")
    else:
        mark.write_text(json.dumps({"opened": datetime.now().isoformat(timespec="seconds"), "spec": spec}, indent=1))
    p = pd.read_pickle(H / "sealed" / "panel_sealed.pkl")
    for h in ["6m", "12m", "24m"]:
        if f"fwd_{h}" in p:
            p[f"x_{h}"] = p[f"fwd_{h}"] - p[f"fwd_{h}_spy"]
    return p
