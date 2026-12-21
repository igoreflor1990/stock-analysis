"""R2b: paired cohort differences, variant minus V1 (same months), with yearly-block t (dev) — for the decision rule.

Run: PYTHONPATH=. .venv/bin/python research/3.5/scripts/R2b_diff.py   (R2B_LOG=1 to log)
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import R2b_common as c  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402

LOG = os.environ.get("R2B_LOG") == "1"


def main():
    for period in ["dev", "val"]:
        base = c.build(period)
        tilt = c.build(period, weights={"intact": 20, "cheap": 20, "quality": 20, "dilution": 40})
        acq = base.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
        acq_t = tilt.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
        vs = {"V2 top10": (base, base.gated, 10, "index"), "V3 top30": (base, base.gated, 30, "index"),
              "V4 dilution 40%": (tilt, tilt.gated, 15, "index"),
              "V5 no high vol": (base, base.gated & ~base.high_vol, 15, "index"),
              "V7 excl acquisition-distorted": (base, base.gated & ~acq, 15, "index"),
              "V9 V4+V5+V7": (tilt, tilt.gated & ~tilt.high_vol & ~acq_t, 15, "index"),
              "V10 dilution only top15": (base, base.gated, 15, "S_dilution")}
        for oc in ["x_12m", "x_24m"]:
            _, v1, _ = c.simulate(base, base.gated, 15, "index", oc)
            print(f"\n== {period} {oc}: variant minus V1 (mean pts, yearly t, share of months better, years better)")
            for name, (d, sel, n, col) in vs.items():
                _, coh, _ = c.simulate(d, sel, n, col, oc)
                diff = (coh - v1).dropna()
                y = diff.groupby(diff.index.year).mean()
                t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
                r = {"diff_vs_V1": round(float(diff.mean()), 4), "t_yearly": round(float(t), 2) if pd.notna(t) else None,
                     "share_months_better": round(float((diff > 0).mean()), 2), "years_better": f"{int((y > 0).sum())}/{len(y)}",
                     "outcome": oc}
                print(f"  {name:32s} {r['diff_vs_V1']:+.3f}  t {r['t_yearly']}  months better {r['share_months_better']}  years {r['years_better']}")
                if LOG:
                    ev.log_variant("R2b paired: variant minus V1 cohort excess", name + f" minus V1 [{oc}]", period, r, agent="R2b")
        # V6 vs V1 on insider months
        for oc in ["x_12m", "x_24m"]:
            dd = base[base.month >= pd.Timestamp("2020-07-01")]
            _, v1, _ = c.simulate(dd, dd.gated, 15, "index", oc)
            _, v6, _ = c.simulate(dd, dd.gated & (dd.insider_buyers >= 1), 15, "index", oc)
            diff = (v6 - v1).dropna()
            r = {"diff_vs_V1": round(float(diff.mean()), 4), "share_months_better": round(float((diff > 0).mean()), 2),
                 "months": len(diff), "outcome": oc}
            print(f"  V6 insider required minus V1 {oc}: {r}")
            if LOG:
                ev.log_variant("R2b paired: variant minus V1 cohort excess", f"V6 insider required minus V1 [{oc}]", period, r, agent="R2b")


if __name__ == "__main__":
    main()
