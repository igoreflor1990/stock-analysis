"""Opportunity Index scoring (step 3.2): measures → percentiles → components → index (0–100).

Normalization: each measure becomes a percentile rank (0–100) across the whole universe on the day, so units don't
matter and extreme values can't dominate (no winsorizing needed). 'Lower is better' measures are flipped.
Component = weighted mean of its available measure percentiles; Index = weighted mean of component scores.
Measure lists, directions and weights live in config.toml [score] (set from the Phase 3 study).
"""
import numpy as np
import pandas as pd

from .settings import config


def pct(s: pd.Series, higher_is_better: bool = True) -> pd.Series:
    r = s.rank(pct=True, na_option="keep") * 100
    return r if higher_is_better else 100 - r + 100 / s.notna().sum()


def component(df: pd.DataFrame, measures: dict) -> pd.Series:
    """measures: {column: (weight, higher_is_better)}; missing measures are dropped and weights renormalised."""
    num = pd.Series(0.0, index=df.index)
    den = pd.Series(0.0, index=df.index)
    for col, (w, hib) in measures.items():
        if col not in df:
            continue
        p = pct(df[col], hib)
        num += p.fillna(0) * w
        den += p.notna() * w
    return (num / den).where(den > 0)


def index(df: pd.DataFrame) -> pd.DataFrame:
    cfg = config()["score"]
    out = pd.DataFrame(index=df.index)
    for comp, spec in cfg["components"].items():
        out[comp] = component(df, {m: (v[0], bool(v[1])) for m, v in spec["measures"].items()})
        if spec.get("neutral_when_missing_flag") and spec["neutral_when_missing_flag"] in df:
            out.loc[df[spec["neutral_when_missing_flag"]].fillna(False) & out[comp].isna(), comp] = 50.0
    w = pd.Series({c: s["weight"] for c, s in cfg["components"].items()})
    present = out[w.index].notna()
    out["components_present"] = present.sum(axis=1)
    out["index"] = (out[w.index].fillna(0) * w).sum(axis=1) / (present * w).sum(axis=1)
    return out
