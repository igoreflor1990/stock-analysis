"""One-time hold-out check of the D-056 locked specification (see DECISIONS.md D-056). Reuses R3c/R5 code unchanged,
pointed at the hold-out: signal-side data cut at 2025-11-30 instead of 2023-12-31; separate caches."""
import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import pandas as pd
import T3_common as t3
import R3c_common as c
from pipeline import evaluate as ev
from pipeline.settings import CACHE

SPEC = "D-056 locked spec: >=$10B, punished gate, enough data, excl top-fifth vol and acquisition-distorted, D-054 index, top 10"
OUT = CACHE / "history" / "final"
c.CUT = pd.Timestamp("2025-11-30"); c.SCRATCH = OUT; c._PX = None
t3.FX_CACHE = OUT / "fx_month_end.pkl"
_fx_old = t3.FX
def fx_table():
    if t3.FX_CACHE.exists():
        return pd.read_pickle(t3.FX_CACHE)
    import yfinance as yf
    out = {}
    for cur, (t, usd_per) in t3.FX.items():
        h = yf.Ticker(t).history(start="2023-11-01", end="2025-12-31", auto_adjust=False)["Close"]
        h.index = h.index.tz_localize(None); m = h.resample("BME").last()
        out[cur] = m if usd_per else 1.0 / m
    df = pd.DataFrame(out); df["USD"] = 1.0; df.to_pickle(t3.FX_CACHE); return df
t3.fx_table = fx_table
hold = ev.final_check(SPEC)
_orig_load = ev.load
ev.load = lambda period="dev": hold.copy() if period == "hold" else _orig_load(period)

full = c.with_penalty(c.build("hold"), "p30")
mc = ev.eligible(hold)[["symbol", "month", "mcap"]]
full = full.merge(mc, on=["symbol", "month"], how="left") if "mcap" not in full else full
d = full[full.mcap >= 1e10].copy()
d["vol_rank_pun"] = d[d.punished].groupby("month").vol_3m.rank(pct=True)
d["high_vol"] = d.vol_rank_pun > 0.8
sel = d.gated & ~d.high_vol & ~d.acq
res = {}
for oc in ["x_12m", "x_24m"]:
    r, coh, picks = c.simulate(d, sel, 10, "index", oc)
    allu = full.groupby("month")[oc].mean().reindex(coh.index)
    same = d.groupby("month")[oc].mean().reindex(coh.index)
    res[oc] = {k: r[k] for k in ["months", "avg_names", "mean", "median", "share_beat_spy", "uni_mean", "vs_uni",
                                  "share_beat_uni", "knife_share", "worst", "best", "by_year", "turnover"]}
    res[oc]["vs_all_size_universe"] = round(float((coh - allu).mean()), 4)
    res[oc]["same_size_universe_knife"] = round(float((d.dropna(subset=[oc])[oc] < -0.3).mean()), 3)
    res[oc]["cohorts_vs_same_size"] = {str(k.date()): round(float(v), 3) for k, v in (coh - same).items()}
    if oc == "x_12m":
        pv = picks.dropna(subset=[oc])
        res["top_holdings"] = pv.groupby("symbol")[oc].agg(["count", "mean"]).sort_values("count", ascending=False).head(15).round(3).reset_index().values.tolist()
        r_cap, coh_cap, _ = c.simulate(d, sel, 10, "index", oc, cap=1.0)
        res["x_12m_capped_vs_uni"] = r_cap["vs_uni"]
res["pass"] = bool(res["x_12m"]["vs_uni"] > 0 and res["x_12m"]["share_beat_uni"] > 0.5)
ev.log_variant("FINAL hold-out check (D-056)", SPEC, "hold", res, agent="main")
(OUT / "final_result.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res, indent=1, default=str))
