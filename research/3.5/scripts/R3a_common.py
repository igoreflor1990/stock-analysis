"""R3a shared switches for the round-3 rerun of T1/T3/T4 on the full panel (survivors + companies that stopped trading).

Importing this module patches `pipeline.evaluate.load` (at runtime only; pipeline/ is not modified) so that:
- R3A_PENALTY (default 0.30): the extra loss applied on exit to bankruptcies and unexplained delistings. The panel is
  built with 0.30 (pipeline/delisted_panel.py, Shumway 1997). For other values the affected forward returns are rebuilt:
  (1 + fwd) / (1 - 0.30) * (1 - penalty) - 1, only on rows whose window ran past the exit (fwd_*_ended) and whose
  exit reason is in BAD_EXITS. Penalty 1.0 = total loss at exit (then SPY for the rest of the window is moot: return −100%).
- R3A_SAMPLE: 'full' (default) or 'surv' (companies still listed only; for attribution against round 1).
Hold-out rule untouched: the wrapped function still refuses 'hold'.
"""
import os

import numpy as np
import pandas as pd

from pipeline import evaluate as ev
from pipeline.delisted_panel import BAD_EXITS, PERF_DELIST

PENALTY = float(os.environ.get("R3A_PENALTY", str(PERF_DELIST)))
SAMPLE = os.environ.get("R3A_SAMPLE", "full")
TAG = f"{SAMPLE}_pen{int(round(PENALTY * 100))}"
SCR = "/private/tmp/claude-501/s/807778857753/scratchpad"
AGENT = "R3a"

_orig_load = getattr(ev, "_r3a_orig_load", ev.load)
ev._r3a_orig_load = _orig_load


def reprice(p: pd.DataFrame, penalty: float) -> pd.DataFrame:
    if abs(penalty - PERF_DELIST) < 1e-12:
        return p
    p = p.copy()
    bad = p.exit_reason.isin(BAD_EXITS)
    for h in ["6m", "12m", "24m"]:
        m = bad & p[f"fwd_{h}_ended"].fillna(False).astype(bool)
        p.loc[m, f"fwd_{h}"] = (1 + p.loc[m, f"fwd_{h}"]) / (1 - PERF_DELIST) * (1 - penalty) - 1
        p[f"x_{h}"] = p[f"fwd_{h}"] - p[f"fwd_{h}_spy"]
    return p


def load(period: str = "dev") -> pd.DataFrame:
    p = _orig_load(period)
    p["delisted"] = p.delisted.fillna(False).astype(bool)
    p = reprice(p, PENALTY)
    if SAMPLE == "surv":
        p = p[~p.delisted]
    return p


ev.load = load


def variant_suffix() -> str:
    """Appended to logged variant names when not the main run, so the log shows which sample/penalty was used."""
    return "" if TAG == f"full_pen{int(round(PERF_DELIST * 100))}" else f" [{TAG}]"
