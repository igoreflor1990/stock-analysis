"""R3c: R2b's portfolio simulation rerun on the full panel (survivors + companies that stopped trading).

Same pre-listed variants V1–V10 as R2b, plus V11 = the current D-054 default exactly as in config.toml
(weights from [score]: Expectations 15 (not computable → dropped), Intact 15, Cheap 15, Quality 15, Dilution 40;
Discover filters: exclude the most volatile fifth of punished names and acquisition-distorted names; top 15).
Because config now carries the D-054 weights, V1's equal weights are passed explicitly (20 each = 25% of the four
computable components, as R2b's V1).

Robustness: exit penalty for bankruptcies/unexplained exits (p0, p30 default, p100); each stock capped at +100% excess.
Run: PYTHONPATH=. .venv/bin/python research/3.5/scripts/R3c_run.py   (R3C_LOG=1 appends to variants_log.jsonl)
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import R3c_common as c  # noqa: E402

from pipeline import evaluate as ev  # noqa: E402

LOG = os.environ.get("R3C_LOG") == "1"
OUT = Path(os.environ.get("R3C_OUT", "/private/tmp/claude-501/s/807778857753/scratchpad/r3c_results.json"))
Q = "R3c portfolio (full panel incl. delisted): top-N gated names by historical index, equal weight, overlapping monthly cohorts"
INS_START = pd.Timestamp("2020-07-01")
EQUAL = {"intact": 20, "cheap": 20, "quality": 20, "dilution": 20}
TILT = {"intact": 20, "cheap": 20, "quality": 20, "dilution": 40}
MODES = ["p30", "p0", "p100"]


def variants(base, tilt, dflt):
    return {
        "V1 base top15": (base, base.gated, 15, "index"),
        "V2 top10": (base, base.gated, 10, "index"),
        "V3 top30": (base, base.gated, 30, "index"),
        "V4 dilution 40%": (tilt, tilt.gated, 15, "index"),
        "V5 no high vol": (base, base.gated & ~base.high_vol, 15, "index"),
        "V6 insider buying required (2020-07+)": (base, base.gated & (base.insider_buyers >= 1), 15, "index"),
        "V7 excl acquisition-distorted": (base, base.gated & ~base.acq, 15, "index"),
        "V9 V4+V5+V7": (tilt, tilt.gated & ~tilt.high_vol & ~tilt.acq, 15, "index"),
        "V10 dilution only top15": (base, base.gated, 15, "S_dilution"),
        "V11 D-054 default (config)": (dflt, dflt.gated & ~dflt.high_vol & ~dflt.acq, 15, "index"),
    }


def frames(period, mode):
    base = c.with_penalty(c.build(period, weights=EQUAL), mode)
    tilt = c.with_penalty(c.build(period, weights=TILT), mode)
    dflt = c.with_penalty(c.build(period, check_default=True), mode)
    return base, tilt, dflt


def vname(name, oc):
    if oc == "x_12m":
        return name
    return "V8 base 24m hold" if name == "V1 base top15" else name + " [24m]"


def run_period(period: str) -> dict:
    res = {"modes": {}}
    for mode in MODES:
        base, tilt, dflt = frames(period, mode)
        r = {"bench_12m": c.bench(base, "x_12m"), "bench_24m": c.bench(base, "x_24m"), "variants": {}, "capped": {}}
        for name, (d, sel, n, col) in variants(base, tilt, dflt).items():
            for oc in ["x_12m", "x_24m"]:
                dd, ss = d, sel
                if name.startswith("V6"):
                    dd = d[d.month >= INS_START]
                    ss = sel.reindex(dd.index)
                out, _, _ = c.simulate(dd, ss, n, col, oc)
                r["variants"][vname(name, oc)] = out
                if LOG:
                    ev.log_variant(Q + f" | exit penalty {mode}", vname(name, oc), period, out, agent="R3c")
                if mode == "p30":   # +100% cap robustness line, default penalty only
                    cp, _, _ = c.simulate(dd, ss, n, col, oc, cap=1.0)
                    r["capped"][vname(name, oc)] = {k: cp[k] for k in ["mean", "median", "share_beat_spy", "vs_uni",
                                                                       "vs_uni_t", "share_beat_uni", "uni_mean", "pun_mean"]}
                    if LOG:
                        ev.log_variant(Q + " | each stock capped at +100% excess", vname(name, oc), period, cp, agent="R3c")
        # V1 restricted to the insider months, for a like-for-like comparison with V6
        for oc in ["x_12m", "x_24m"]:
            dd = base[base.month >= INS_START]
            if len(dd):
                out, _, _ = c.simulate(dd, dd.gated, 15, "index", oc)
                r["variants"][f"V1 same months as V6 ({oc})"] = out
        res["modes"][mode] = r
    base, tilt, dflt = frames(period, "p30")
    gcount = base.groupby("month").gated.sum()
    res["gated_per_month"] = {"mean": round(float(gcount.mean()), 1), "min": int(gcount.min()),
                              "median": float(gcount.median()),
                              "share_months_le_15": round(float((gcount <= 15).mean()), 2),
                              "share_months_le_30": round(float((gcount <= 30).mean()), 2)}
    res["eligible_per_month"] = round(float(base.groupby("month").size().mean()), 1)
    res["dl_share_eligible"] = round(float(base.delisted.mean()), 3)
    res["dl_share_gated"] = round(float(base[base.gated].delisted.mean()), 3)
    # V9 vs V11 overlap (are they the same portfolio?)
    _, _, p9 = c.simulate(tilt, tilt.gated & ~tilt.high_vol & ~tilt.acq, 15, "index")
    _, _, p11 = c.simulate(dflt, dflt.gated & ~dflt.high_vol & ~dflt.acq, 15, "index")
    s9, s11 = p9.groupby("month").symbol.apply(set), p11.groupby("month").symbol.apply(set)
    ov = [len(s9[m] & s11[m]) / max(len(s11[m]), 1) for m in s11.index if m in s9.index]
    res["v9_v11_overlap"] = {"mean_share_same_names": round(sum(ov) / len(ov), 3),
                             "months_identical": round(sum(o == 1 for o in ov) / len(ov), 3)}
    # regime split (descriptive), V1 and V11
    dd = c.spy_drawdown()
    months = sorted(base.month.unique())
    ddm = pd.Series({m: dd.asof(m) for m in months})
    bucket = pd.cut(-ddm, [-1, 0.05, 0.10, 1], labels=["calm (<5%)", "5-10%", ">10%"])
    _, coh1, _ = c.simulate(base, base.gated, 15, "index", "x_12m")
    _, coh11, _ = c.simulate(dflt, dflt.gated & ~dflt.high_vol & ~dflt.acq, 15, "index", "x_12m")
    uni = base.groupby("month").x_12m.mean()
    pun = base[base.punished].groupby("month").x_12m.mean()
    reg = {}
    for b in bucket.cat.categories:
        ms = bucket[bucket == b].index
        runs = (pd.Series(bucket.values == b, index=bucket.index).astype(int).diff().fillna(0) == 1).sum() + int(bucket.iloc[0] == b)
        if not len(ms):
            reg[b] = {"months": 0}
            continue
        reg[b] = {"months": int(len(ms)), "episodes": int(runs),
                  "V1": round(float(coh1.reindex(ms).mean()), 4), "V11": round(float(coh11.reindex(ms).mean()), 4),
                  "V11_share_beat_spy": round(float((coh11.reindex(ms) > 0).mean()), 2),
                  "universe": round(float(uni.reindex(ms).mean()), 4), "punished": round(float(pun.reindex(ms).mean()), 4)}
    res["regime"] = reg
    if LOG:
        ev.log_variant("R3c regime: cohort excess by SPY drawdown at entry", "V1/V11 by SPY drawdown bucket", period, reg, agent="R3c")
    # V11 detail: cohorts, best/worst holdings, delisted holdings
    _, coh, picks = c.simulate(dflt, dflt.gated & ~dflt.high_vol & ~dflt.acq, 15, "index", "x_12m")
    res["v11_cohorts"] = {str(k.date())[:7]: round(float(v), 3) for k, v in coh.items()}
    cols = ["symbol", "month", "x_12m", "exit_reason"]
    res["v11_top_contrib"] = picks.sort_values("x_12m", ascending=False).head(8)[cols].astype(str).values.tolist()
    res["v11_worst_holdings"] = picks.sort_values("x_12m").head(8)[cols].astype(str).values.tolist()
    dl = picks[picks.delisted]
    res["v11_delisted_names"] = (dl.groupby(["symbol", "exit_reason"]).agg(months=("month", "size"), mean_x12=("x_12m", "mean"))
                                 .round(3).reset_index().sort_values("months", ascending=False).astype(str).values.tolist())
    return res


def main():
    out = {p: run_period(p) for p in ["dev", "val"]}
    OUT.write_text(json.dumps(out, indent=1, default=str))
    f = lambda x: float("nan") if x is None else x  # noqa: E731
    for p, r in out.items():
        print(f"\n===== {p} ===== eligible/month {r['eligible_per_month']} dl share {r['dl_share_eligible']} / gated {r['dl_share_gated']}  gated/month {r['gated_per_month']}")
        print("  V9 vs V11 overlap:", r["v9_v11_overlap"])
        for mode, m in r["modes"].items():
            print(f"  --- exit penalty {mode}")
            for oc in ["bench_12m", "bench_24m"]:
                for b, v in m[oc].items():
                    print(f"   {oc} {b:9s} mean {v['mean']:+.3f} med {v['median']:+.3f} beatS {v['share_beat_spy']:.2f} t {f(v['t_yearly']):.2f} knife {v['knife_share']:.3f} n {v['avg_names']} dl {v['dl_share']} dl_mean {v['dl_mean']:+.3f} surv {v['survivor_mean']:+.3f}")
            print(f"   {'variant':42s} {'mths':>4} {'nm':>5} {'mean':>7} {'med':>7} {'beatS':>5} {'t':>5} {'worst':>7} {'knife':>5} {'turn':>4} {'vsU':>7} {'tU':>5} {'bU':>4} {'vsP':>7} {'tP':>5} {'dl%':>5} {'dlN':>3} {'dlMean':>7} {'badN':>4} {'badMean':>7}")
            for k, v in m["variants"].items():
                print(f"   {k[:42]:42s} {v['months']:4d} {v['avg_names']:5.1f} {v['mean']:+7.3f} {v['median']:+7.3f} {v['share_beat_spy']:5.2f} {f(v['t_yearly']):5.2f} "
                      f"{v['worst']:+7.3f} {v['knife_share']:5.3f} {f(v['turnover']):4.2f} {v['vs_uni']:+7.3f} {f(v['vs_uni_t']):5.2f} {v['share_beat_uni']:4.2f} "
                      f"{v['vs_pun']:+7.3f} {f(v['vs_pun_t']):5.2f} {v['dl_share_holdings']:5.3f} {v['dl_distinct']:3d} {f(v['dl_mean']):+7.3f} {v['dl_bad_exit_distinct']:4d} {f(v['dl_bad_mean']):+7.3f}")
            if mode == "p30":
                print("   capped +100%:")
                for k, v in m["capped"].items():
                    print(f"   {k[:42]:42s} mean {v['mean']:+.3f} med {v['median']:+.3f} beatS {v['share_beat_spy']:.2f} vsU {v['vs_uni']:+.3f} tU {f(v['vs_uni_t']):.2f} bU {v['share_beat_uni']:.2f} uni {v['uni_mean']:+.3f} pun {v['pun_mean']:+.3f}")
        print("  regime:", json.dumps(r["regime"]))
        print("  V11 by year:", r["modes"]["p30"]["variants"]["V11 D-054 default (config)"]["by_year"])
        print("  V11 top:", r["v11_top_contrib"])
        print("  V11 worst:", r["v11_worst_holdings"])
        print("  V11 delisted held:", r["v11_delisted_names"][:25])


if __name__ == "__main__":
    main()
