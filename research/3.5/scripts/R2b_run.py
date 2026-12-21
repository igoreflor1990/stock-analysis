"""R2b: portfolio simulation of the historical index; pre-listed variants V1–V10 and the regime split.

Run: PYTHONPATH=. .venv/bin/python research/3.5/scripts/R2b_run.py   (set R2B_LOG=1 to append to variants_log.jsonl)
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import R2b_common as c  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402

LOG = os.environ.get("R2B_LOG") == "1"
OUT = Path(os.environ.get("R2B_OUT", "/private/tmp/claude-501/s/807778857753/scratchpad/r2b_results.json"))
Q = "R2b portfolio: top-N gated names by historical index, equal weight, overlapping monthly cohorts"
INS_START = pd.Timestamp("2020-07-01")


def run_period(period: str) -> dict:
    base = c.build(period, check_default=True)
    tilt = c.build(period, weights={"intact": 20, "cheap": 20, "quality": 20, "dilution": 40})
    res = {"bench_12m": c.bench(base, "x_12m"), "bench_24m": c.bench(base, "x_24m")}
    gcount = base.groupby("month").gated.sum()
    res["gated_per_month"] = {"mean": round(float(gcount.mean()), 1), "min": int(gcount.min()),
                              "share_months_le_10": round(float((gcount <= 10).mean()), 2),
                              "share_months_le_15": round(float((gcount <= 15).mean()), 2),
                              "share_months_le_30": round(float((gcount <= 30).mean()), 2)}
    acq = base.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool)
    variants = {
        "V1 base top15": (base, base.gated, 15, "index"),
        "V2 top10": (base, base.gated, 10, "index"),
        "V3 top30": (base, base.gated, 30, "index"),
        "V4 dilution 40%": (tilt, tilt.gated, 15, "index"),
        "V5 no high vol": (base, base.gated & ~base.high_vol, 15, "index"),
        "V6 insider buying required (2020-07+)": (base, base.gated & (base.insider_buyers >= 1), 15, "index"),
        "V7 excl acquisition-distorted": (base, base.gated & ~acq, 15, "index"),
        "V9 V4+V5+V7": (tilt, tilt.gated & ~tilt.high_vol & ~tilt.i_acquisition_distorted.astype("boolean").fillna(False).astype(bool), 15, "index"),
        "V10 dilution only top15": (base, base.gated, 15, "S_dilution"),
    }
    res["variants"] = {}
    series = {}
    for name, (d, sel, n, col) in variants.items():
        for oc in ["x_12m", "x_24m"]:
            dd = d
            if name.startswith("V6"):
                dd = d[d.month >= INS_START]
                sel = sel.reindex(dd.index)
            r, coh, _ = c.simulate(dd, sel, n, col, oc)
            vname = name if oc == "x_12m" else (name + " [24m]" if name != "V1 base top15" else "V8 base 24m hold")
            res["variants"][vname] = r
            series[vname] = coh
            if LOG:
                ev.log_variant(Q, vname, period, r, agent="R2b")
    # V1 restricted to the insider months, for a like-for-like comparison with V6
    for oc in ["x_12m", "x_24m"]:
        dd = base[base.month >= INS_START]
        if len(dd):
            r, _, _ = c.simulate(dd, dd.gated, 15, "index", oc)
            res["variants"][f"V1 same months as V6 ({oc})"] = r
    # regime split (descriptive)
    dd = c.spy_drawdown()
    months = sorted(base.month.unique())
    ddm = pd.Series({m: dd.asof(m) for m in months})
    bucket = pd.cut(-ddm, [-1, 0.05, 0.10, 1], labels=["calm (<5%)", "5-10%", ">10%"])
    _, coh, _ = c.simulate(base, base.gated, 15, "index", "x_12m")
    uni = base.groupby("month").x_12m.mean()
    pun = base[base.punished].groupby("month").x_12m.mean()
    reg = {}
    for b in bucket.cat.categories:
        ms = bucket[bucket == b].index
        runs = (pd.Series(bucket.values == b, index=bucket.index).astype(int).diff().fillna(0) == 1).sum() + int(bucket.iloc[0] == b)
        reg[b] = {"months": int(len(ms)), "episodes": int(runs),
                  "months_list": [str(m.date())[:7] for m in ms] if b != "calm (<5%)" else None,
                  "V1": round(float(coh.reindex(ms).mean()), 4) if len(ms) else None,
                  "V1_share_beat_spy": round(float((coh.reindex(ms) > 0).mean()), 2) if len(ms) else None,
                  "universe": round(float(uni.reindex(ms).mean()), 4) if len(ms) else None,
                  "punished": round(float(pun.reindex(ms).mean()), 4) if len(ms) else None,
                  "gated_names": round(float(base[base.month.isin(ms)].groupby("month").gated.sum().mean()), 1) if len(ms) else None}
    res["regime"] = reg
    if LOG:
        ev.log_variant("R2b regime: V1 cohort excess by SPY drawdown at entry", "V1 by SPY drawdown bucket", period, reg, agent="R2b")
    # V1 cohorts and holdings detail for the report
    r, coh, picks = c.simulate(base, base.gated, 15, "index", "x_12m")
    res["v1_cohorts"] = {str(k.date())[:7]: round(float(v), 3) for k, v in coh.items()}
    res["v1_top_contrib"] = picks.sort_values("x_12m", ascending=False).head(8)[["symbol", "month", "x_12m"]].astype(str).values.tolist()
    res["v1_worst_holdings"] = picks.sort_values("x_12m").head(8)[["symbol", "month", "x_12m"]].astype(str).values.tolist()
    # robustness (not a variant): cap each stock's excess at +100% to see if a few outliers drive the mean
    pc = picks.assign(xc=picks.x_12m.clip(upper=1.0))
    res["v1_mean_capped_100pct"] = round(float(pc.groupby("month").xc.mean().mean()), 4)
    ub = base.assign(xc=base.x_12m.clip(upper=1.0))
    res["uni_mean_capped_100pct"] = round(float(ub.groupby("month").xc.mean().mean()), 4)
    res["pun_mean_capped_100pct"] = round(float(ub[ub.punished].groupby("month").xc.mean().mean()), 4)
    return res


def main():
    out = {p: run_period(p) for p in ["dev", "val"]}
    OUT.write_text(json.dumps(out, indent=1, default=str))
    for p, r in out.items():
        print(f"\n===== {p} =====  gated/month {r['gated_per_month']}")
        for b, v in r["bench_12m"].items():
            print(f"  bench12 {b:9s} {v}")
        for b, v in r["bench_24m"].items():
            print(f"  bench24 {b:9s} {v}")
        print(f"  {'variant':44s} {'mths':>4} {'nm':>5} {'mean':>7} {'med':>7} {'beatS':>6} {'worst':>7} {'knife':>6} {'turn':>5} {'t':>5} {'vsU':>7} {'tU':>5} {'bU':>5} {'vsP':>7} {'tP':>5}")
        for k, v in r["variants"].items():
            print(f"  {k:44s} {v['months']:4d} {v['avg_names']:5.1f} {v['mean']:+7.3f} {v['median']:+7.3f} {v['share_beat_spy']:6.2f} "
                  f"{v['worst']:+7.3f} {v['knife_share']:6.3f} {v['turnover'] if v['turnover'] is not None else float('nan'):5.2f} "
                  f"{v['t_yearly'] if v['t_yearly'] is not None else float('nan'):5.2f} {v['vs_uni']:+7.3f} "
                  f"{v['vs_uni_t'] if v['vs_uni_t'] is not None else float('nan'):5.2f} {v['share_beat_uni']:5.2f} {v['vs_pun']:+7.3f} "
                  f"{v['vs_pun_t'] if v['vs_pun_t'] is not None else float('nan'):5.2f}")
        print("  regime:", json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'months_list'} for k, v in r["regime"].items()}))
        print("  capped:", r["v1_mean_capped_100pct"], r["uni_mean_capped_100pct"], r["pun_mean_capped_100pct"])
        print("  V1 by year:", r["variants"]["V1 base top15"]["by_year"])
        print("  top contrib:", r["v1_top_contrib"])
        print("  worst:", r["v1_worst_holdings"])


if __name__ == "__main__":
    main()
