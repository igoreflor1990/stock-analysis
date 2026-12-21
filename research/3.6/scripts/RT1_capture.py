"""RT-stats (red team 1): rebuild the exact flagged (company, month) sets of every dev rule the four teams logged,
by re-executing their round scripts with harness.assess/record intercepted (nothing is written to the variants log,
B_results.jsonl is redirected to a scratch file, and any 'val' frame request is answered with the dev frame, so no
val outcome is read). Output: cache/history/tournament/RT1_rules.pkl = list of dicts {agent, rule, keys}, where keys
are the (symbol, month) rows each rule selects (after rank/top-n for portfolio rules).
"""
import io
import runpy
import sys
import contextlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SCR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCR))

from pipeline import harness as hz  # noqa: E402
from pipeline.settings import CACHE  # noqa: E402

OUT = CACHE / "history" / "tournament" / "RT1_rules.pkl"
_real_assess, _real_frame = hz.assess, hz.frame
_last = {}
captured = []


def frame(period):
    return _real_frame("dev")            # never load val here


def assess(d, mask, rank=None, n=None, outcome="x_12m"):
    if outcome == "x_12m":
        s = d[mask.reindex(d.index).fillna(False).astype(bool)]
        if rank is not None and n is not None:
            s = s[s[rank].notna()].sort_values(rank, ascending=False).groupby("month").head(n)
        _last["keys"] = list(zip(s.symbol, s.month))
    return _real_assess(d, mask, rank=rank, n=n, outcome=outcome)


def record(agent, rule, period, result, question="tournament"):
    if period == "dev" and question == "tournament":
        captured.append({"agent": agent, "rule": rule, "keys": _last.get("keys", []),
                         "excess": result.get("excess_vs_bench"), "t": result.get("t_yearly")})


hz.assess, hz.frame, hz.record = assess, frame, record
import B_lib  # noqa: E402
B_lib.RESULTS = Path("/private/tmp/claude-501/s/807778857753/scratchpad/RT1_B_results_dummy.jsonl")

scripts = ([f"A_round{i}.py" for i in range(1, 9)] + [f"B_round{i}.py" for i in range(1, 10)]
           + [f"C_round{i}.py" for i in range(1, 9)] + [f"D_run{i}.py" for i in range(1, 8)])
import os  # noqa: E402
os.chdir(ROOT)
for s in scripts:
    buf = io.StringIO()
    n0 = len(captured)
    with contextlib.redirect_stdout(buf):
        runpy.run_path(str(SCR / s), run_name="__main__")
    print(s, "captured", len(captured) - n0, flush=True)

pd.to_pickle(captured, OUT)
print("total", len(captured))
