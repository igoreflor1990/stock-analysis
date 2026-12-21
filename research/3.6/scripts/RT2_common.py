"""RT-audit (red team 2): rebuild the three candidate masks exactly as the teams defined them, for audit.

A42: punished & large & eps_yoy < 0 & d_dil_1y <= 0.02           (A_common.frame + A_sue.pkl)
C24: punished & nb182 >= 1 & usd182 > usd_s182                     (C_common.load + C_features.pkl)
B53: punished & large & oh3_l_pgp <= -0.40                         (B_lib.load + B_features.pkl)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from pipeline import harness as hz  # noqa: E402
from pipeline.settings import CACHE  # noqa: E402

T = CACHE / "history" / "tournament"


def frame(period):
    d = hz.frame(period)
    a = pd.read_pickle(T / "A_sue.pkl")
    d = d.reset_index().merge(a, on=["symbol", "month"], how="left").set_index("index")
    c = pd.read_pickle(T / "C_features.pkl")
    d = d.reset_index().merge(c, on=["cik", "month"], how="left", suffixes=("", "_c")).set_index("index")
    for col in ["nb182", "usd182", "usd_s182", "ns182"]:
        d[col] = d[col].fillna(0)
    b = pd.read_pickle(T / "B_features.pkl")[["oh3_l_pgp", "l_pgp", "symbol", "month"]]
    d = d.reset_index().merge(b, on=["symbol", "month"], how="left").set_index("index")
    d["P"] = d.excess_decline <= -0.25
    d["L"] = d["size"] == "large"
    d["A42"] = d.P & d.L & (d.eps_yoy < 0) & (d.d_dil_1y <= 0.02)
    d["C24"] = d.P & (d.nb182 >= 1) & (d.usd182 > d.usd_s182)
    d["B53"] = d.P & d.L & (d.oh3_l_pgp <= -0.40)
    return d
