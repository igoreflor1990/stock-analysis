"""Shared scoring for the methodology tournament (research/3.6_tournament_protocol.md).

Every team scores its candidate rules with the same function so results are comparable:
    from pipeline import harness as hz
    d = hz.frame("dev")                       # eligible rows, outcomes, size buckets (all companies incl. delisted)
    r = hz.assess(d, mask)                    # event study: every flagged (company, month) vs its benchmark
    r = hz.assess(d, mask, rank="score", n=10)  # portfolio: top n flagged by a score each month
    hz.record("T-news", "rule name", "dev", r) # logs to cache/history/variants_log.jsonl (counts toward the search budget)

Benchmark: the equal-weight average outcome of all eligible companies in the same month AND the same size bucket
(small < $2B, mid $2–10B, large ≥ $10B, by that month's market cap). So a rule gets no credit for size tilts.
Outcome: x_12m (12-month return minus SPY); x_24m secondary. Companies that stopped trading use the exit rule of
research/3.5_validation_protocol.md.
"""
import numpy as np
import pandas as pd

from . import evaluate as ev

BUCKETS = [(0, 2e9, "small"), (2e9, 1e10, "mid"), (1e10, np.inf, "large")]


def frame(period: str) -> pd.DataFrame:
    """Eligible rows for 'dev' or 'val' (the hold-out and the sealed set are not reachable here)."""
    d = ev.eligible(ev.load(period)).copy()
    d["delisted"] = d.get("delisted", False)
    d["delisted"] = d.delisted.fillna(False).astype(bool)
    d["size"] = pd.cut(d.mcap, [b[0] for b in BUCKETS] + [np.inf], labels=[b[2] for b in BUCKETS], right=False)
    for oc in ["x_12m", "x_24m"]:
        d[f"bench_{oc}"] = d.groupby(["month", "size"], observed=True)[oc].transform("mean")
        d[f"rel_{oc}"] = d[oc] - d[f"bench_{oc}"]
    return d


def _yt(s: pd.Series):
    y = s.groupby(s.index.year).mean()
    if len(y) < 3 or y.std(ddof=1) == 0:
        return None, int((y > 0).sum()), int(len(y))
    return round(float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y)))), 2), int((y > 0).sum()), int(len(y))


def assess(d: pd.DataFrame, mask: pd.Series, rank: str | None = None, n: int | None = None,
           outcome: str = "x_12m") -> dict:
    """Standard statistics for a rule. mask: boolean Series aligned to d (True = flagged)."""
    rel = f"rel_{outcome}"
    s = d[mask.reindex(d.index).fillna(False).astype(bool)]
    if rank is not None and n is not None:
        s = s[s[rank].notna()].sort_values(rank, ascending=False).groupby("month").head(n)
    s = s.dropna(subset=[outcome, rel])
    if s.empty:
        return {"n_events": 0}
    coh = s.groupby("month")[rel].mean()          # each month weighted equally
    t, ypos, ny = _yt(coh)
    names = s.symbol.value_counts()
    return {
        "n_events": int(len(s)), "n_names": int(names.size), "months": int(coh.size),
        "per_month": round(float(s.groupby("month").size().mean()), 1),
        "excess_vs_bench": round(float(coh.mean()), 4),          # main effect: points vs same-month, same-size peers
        "median_event_vs_bench": round(float(s[rel].median()), 4),
        "precision": round(float((s[rel] > 0).mean()), 3),        # share of flagged names that beat their benchmark
        "lose30_vs_spy": round(float((s[outcome] < -0.30).mean()), 3),
        "bench_lose30": round(float((d.dropna(subset=[outcome])[outcome] < -0.30).mean()), 3),
        "t_yearly": t, "years_positive": f"{ypos}/{ny}",
        "top_name_share": round(float(names.iloc[0] / len(s)), 3), "top_name": names.index[0],
        "large_share": round(float((s["size"] == "large").mean()), 3),
        "delisted_share": round(float(s.delisted.mean()), 3),
        "by_year": {int(k): round(float(v), 3) for k, v in coh.groupby(coh.index.year).mean().items()},
    }


def promotion_check(dev: dict, min_names: int = 30) -> dict:
    """The tournament's bar for promoting a rule from 2012–2021 to the next stage (stricter than D-051's, because
    many rules are tried)."""
    if not dev.get("n_events"):
        return {"promote": False}
    y, n = (int(x) for x in dev["years_positive"].split("/"))
    checks = {
        "excess >= +5 pts/yr": dev["excess_vs_bench"] >= 0.05,
        "t_yearly >= 2.5": (dev["t_yearly"] or 0) >= 2.5,
        "positive in >= 70% of years": n > 0 and y / n >= 0.7,
        "precision >= 0.55": dev["precision"] >= 0.55,
        f">= {min_names} distinct companies": dev["n_names"] >= min_names,
        "no company > 10% of events": dev["top_name_share"] <= 0.10,
    }
    return {"promote": all(checks.values()), **checks}


def record(agent: str, rule: str, period: str, result: dict, question: str = "tournament") -> None:
    ev.log_variant(question, rule, period, result, agent=agent)
