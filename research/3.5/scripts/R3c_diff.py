"""R3c: paired cohort differences on the full panel (incl. delisted): variant minus V1 (same months), yearly-block t
(dev) — the protocol's decision rule — plus V11 (D-054 default) minus V9, and V11 minus the benchmarks.
Default exit penalty (−30%); also each stock capped at +100% for V11 − V1.

Run: PYTHONPATH=. .venv/bin/python research/3.5/scripts/R3c_diff.py   (R3C_LOG=1 to log)
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import R3c_common as c  # noqa: E402
from R3c_run import EQUAL, TILT, variants  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402

LOG = os.environ.get("R3C_LOG") == "1"
OUT = Path("/private/tmp/claude-501/s/807778857753/scratchpad/r3c_diff.json")


def paired(a: pd.Series, b: pd.Series, oc: str) -> dict:
    diff = (a - b).dropna()
    y = diff.groupby(diff.index.year).mean()
    t = y.mean() / (y.std(ddof=1) / np.sqrt(len(y))) if len(y) > 2 else np.nan
    return {"diff": round(float(diff.mean()), 4), "t_yearly": round(float(t), 2) if pd.notna(t) else None,
            "share_months_better": round(float((diff > 0).mean()), 2), "years_better": f"{int((y > 0).sum())}/{len(y)}",
            "by_year": {int(k): round(float(v), 3) for k, v in y.items()}, "months": int(len(diff)), "outcome": oc}


def main():
    res = {}
    for period in ["dev", "val"]:
        base = c.build(period, weights=EQUAL)
        tilt = c.build(period, weights=TILT)
        dflt = c.build(period)
        vs = {k: v for k, v in variants(base, tilt, dflt).items() if not k.startswith(("V1 ", "V6"))}
        res[period] = {}
        for oc in ["x_12m", "x_24m"]:
            for cap in [None, 1.0]:
                tag = f"{oc}" + (" capped+100%" if cap else "")
                _, v1, _ = c.simulate(base, base.gated, 15, "index", oc, cap=cap)
                print(f"\n== {period} {tag}: variant minus V1 (mean, yearly t, share of months better, years better)")
                out = {}
                for name, (d, sel, n, col) in vs.items():
                    _, coh, _ = c.simulate(d, sel, n, col, oc, cap=cap)
                    r = paired(coh, v1, tag)
                    out[name] = r
                    print(f"  {name:32s} {r['diff']:+.3f}  t {r['t_yearly']}  months better {r['share_months_better']}  years {r['years_better']}")
                    if LOG:
                        ev.log_variant("R3c paired (full panel): variant minus V1 cohort excess", f"{name} minus V1 [{tag}]",
                                       period, r, agent="R3c")
                # V11 vs V9 and vs benchmarks
                dd = dflt.assign(**{oc: dflt[oc].clip(upper=cap)}) if cap else dflt
                _, v11, _ = c.simulate(dflt, dflt.gated & ~dflt.high_vol & ~dflt.acq, 15, "index", oc, cap=cap)
                _, v9, _ = c.simulate(tilt, tilt.gated & ~tilt.high_vol & ~tilt.acq, 15, "index", oc, cap=cap)
                _, v10, _ = c.simulate(base, base.gated, 15, "S_dilution", oc, cap=cap)
                spy0 = pd.Series(0.0, index=v11.index)
                extra = {"V11 minus V9": paired(v11, v9, tag),
                         "V10 minus V11 (post-hoc)": paired(v10, v11, tag), "V11 minus SPY": paired(v11, spy0, tag),
                         "V11 minus universe": paired(v11, dd.groupby("month")[oc].mean(), tag),
                         "V11 minus all punished": paired(v11, dd[dd.punished].groupby("month")[oc].mean(), tag),
                         "universe minus SPY": paired(dd.groupby("month")[oc].mean(), spy0, tag)}
                for k, r in extra.items():
                    print(f"  {k:32s} {r['diff']:+.3f}  t {r['t_yearly']}  months better {r['share_months_better']}  years {r['years_better']}  {r['by_year'] if period == 'dev' else ''}")
                    if LOG:
                        ev.log_variant("R3c paired (full panel): D-054 default vs V9 and benchmarks", f"{k} [{tag}]",
                                       period, r, agent="R3c")
                out.update(extra)
                res[period][tag] = out
        # V6 vs V1 on insider months (survivors only in effect: delisted names have no insider data)
        for oc in ["x_12m", "x_24m"]:
            dd = base[base.month >= pd.Timestamp("2020-07-01")]
            _, v1, _ = c.simulate(dd, dd.gated, 15, "index", oc)
            _, v6, _ = c.simulate(dd, dd.gated & (dd.insider_buyers >= 1), 15, "index", oc)
            r = paired(v6, v1, oc)
            res[period][f"V6 minus V1 {oc}"] = r
            print(f"  V6 insider required minus V1 {oc}: {r['diff']:+.3f} months better {r['share_months_better']} ({r['months']} months)")
            if LOG:
                ev.log_variant("R3c paired (full panel): variant minus V1 cohort excess", f"V6 insider required minus V1 [{oc}]",
                               period, r, agent="R3c")
    OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
