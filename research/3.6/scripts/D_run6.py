"""Team D round 6 (D48–D51): add the D-053/D-054 volatility filter (falling-knife guard) to the momentum rules.
Written AFTER the finalists failed on val (2022–2023): any val read of these is val-informed and is labelled so."""
import pandas as pd
from pipeline.settings import CACHE
from D_common import load, run, show

TF = pd.read_pickle(CACHE / "history" / "r3b_features.pkl")[["symbol", "month", "vol_3m"]]


def prep(period):
    d = load(period).merge(TF, on=["symbol", "month"], how="left")
    pv = d.vol_3m.where(d.P)
    d["vol_q_p"] = pv.groupby(d.month).rank(pct=True)            # within the month's punished names
    d["vol_q_all"] = d.groupby("month").vol_3m.rank(pct=True)     # within all eligible
    return d


def rules(d):
    P, dil, sr = d.P, d.d_dil_1y, d.sue_rev
    A = P & (dil <= 0.03) & (sr > 0) & (d.yoy_0 > 0)
    C = P & (dil <= 0.03) & (sr > 0) & (d.acc2 > 0)
    return {
        "D48 D31 & vol not top fifth of punished": A & (d.vol_q_p <= 0.8),
        "D49 D31 & vol below eligible median": A & (d.vol_q_all <= 0.5),
        "D50 D22 & vol not top fifth of punished": C & (d.vol_q_p <= 0.8),
        "D51 D31 & vol not top fifth & large": A & (d.vol_q_p <= 0.8) & (d["size"] == "large"),
    }


if __name__ == "__main__":
    d = prep("dev")
    show(run(d, rules(d), "dev"))
