"""R3b (rerun of T2 on the full panel incl. delisted) Q4 (technicals as an index weight vs separate timing) and Q5 (holding horizon)."""
import numpy as np
import pandas as pd

import R3b_common as c
from pipeline import evaluate as e

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
from pipeline.delisted_panel import daily_prices
y = daily_prices()["Adj Close"]["SPY"]
SPY = y[y.index <= "2023-12-31"]
full = c.load("dev+val")  # used only for the waiting test's later entry months (all <= 2023-12)


def regress(d, ys="x_12m", xs=("fund_proxy", "depth", "stab_score")):
    coefs = {}
    for m, g in d.dropna(subset=[ys, *xs]).groupby("month"):
        if len(g) < 15:
            continue
        Y = g[ys].rank(pct=True) - 0.5
        X = np.column_stack([np.ones(len(g))] + [g[x].rank(pct=True) - 0.5 for x in xs])
        b = np.linalg.lstsq(X, Y, rcond=None)[0]
        coefs[m] = b[1:]
    cf = pd.DataFrame(coefs, index=xs).T
    return {x: c.yearly_t(cf[x])[:2] for x in xs}


out = {}
for period in ["dev", "val"]:
    p = c.load(period)
    for setname in ["punished", "eligible"]:
        d = c.add_scores(p[p[setname]])
        d["blend"] = 0.85 * d.fund_proxy + 0.15 * d.stab_score
        d["blend_fund_rank"] = d.groupby("month").fund_proxy.rank(pct=True)
        d["blend_rank"] = d.groupby("month").blend.rank(pct=True)
        for v, sig in [("V4.1 stab_score raw IC", "stab_score"), ("V4.3a fund_proxy alone", "fund_proxy"), ("V4.3b 0.85 proxy + 0.15 stab", "blend")]:
            for o in ["x_12m", "x_24m"]:
                ic = e.ic(d, sig, o); sp = e.spread(d, sig, o)
                r = {"set": setname, "mean_ic": ic.get("mean_ic"), "t_yearly": ic.get("t_yearly"), "by_year": ic.get("by_year"),
                     "quintiles": sp.get("quintile_mean"), "q5_minus_q1": sp.get("top_minus_bottom"), "tail_by_q": c.tail_by_q(d, sig, o)}
                e.log_variant(f"R3b T2rerun-Q4 timing in index? ({setname})", f"{v} -> {o}", period, r, agent="R3b")
                out[(period, setname, v, o)] = r
                print(period, setname, v, o, r["mean_ic"], r["t_yearly"], r["q5_minus_q1"], "tails Q1..Q5", r["tail_by_q"])
        # top-fifth overlap between proxy and blend (how much the ranking changes)
        ov = []
        for m, g in d.dropna(subset=["fund_proxy", "blend"]).groupby("month"):
            a = set(g.nlargest(max(1, len(g) // 5), "fund_proxy").symbol); b = set(g.nlargest(max(1, len(g) // 5), "blend").symbol)
            ov.append(len(a & b) / len(a))
        print("  top-fifth overlap proxy vs blend", round(float(np.mean(ov)), 2))
        reg = regress(d)
        e.log_variant(f"R3b T2rerun-Q4 timing in index? ({setname})", "V4.2 incremental: rank regression x_12m ~ fund_proxy + depth + stab_score", period, reg, agent="R3b")
        print(period, setname, "V4.2 regression coef (mean, yearly t):", reg)
        out[(period, setname, "V4.2")] = reg

# ---- V4.4 waiting cost (punished signals; later entries must stay <= 2023-12) ----
full = full.sort_values(["symbol", "month"])
months = sorted(full.month.unique())
midx = {m: i for i, m in enumerate(months)}
key = full.set_index(["symbol", "month"])
spy_at = SPY.reindex(pd.DatetimeIndex(sorted(set(full.date))), method="ffill")
lab = key["lab_balanced"]
last_m = full.groupby("symbol").month.max().to_dict()
for period, (lo, hi) in {"dev": ("2012-01-01", "2021-06-30"), "val": ("2022-01-01", "2023-06-30")}.items():
    sig = full[full.punished & (full.month >= lo) & (full.month <= hi)]
    rows = []
    for _, r in sig.iterrows():
        i = midx[r.month]
        k_hit = None
        for k in range(0, 7):
            if i + k >= len(months):
                break
            lb = lab.get((r.symbol, months[i + k]))
            if lb in ("Basing", "Recovering"):
                k_hit = k; break
        k = k_hit if k_hit is not None else 6
        if i + k >= len(months):
            continue
        mk = months[i + k]
        if (r.symbol, mk) not in key.index:
            # R3b adaptation: a company that stopped trading before the wait ended was never bought by the waiter
            # (held SPY: excess 0); the buy-now side takes the row's exit-adjusted 12-month excess (end date t+12
            # instead of t+k+12; after the exit both legs are SPY, so this is a close approximation).
            if r.get("delisted") == True and last_m.get(r.symbol, mk) < mk and pd.notna(r.x_12m):
                rows.append({"month": r.month, "symbol": r.symbol, "lab0": r.lab_balanced, "k": k, "turned": False,
                             "now_x": r.x_12m, "wait_x": 0.0, "now_x12": r.x_12m, "exited_while_waiting": True})
            continue
        later = key.loc[(r.symbol, mk)]
        if pd.isna(later.fwd_12m) or pd.isna(r.price):
            continue
        s0, sk = spy_at.loc[r.date], spy_at.loc[later.date]
        stock_now = later.price / r.price * (1 + later.fwd_12m) - 1
        spy_now = sk / s0 * (1 + later.fwd_12m_spy) - 1
        now_x = stock_now - spy_now
        wait_x = sk / s0 * (later.fwd_12m - later.fwd_12m_spy)
        rows.append({"month": r.month, "symbol": r.symbol, "lab0": r.lab_balanced, "k": k, "turned": k_hit is not None,
                     "now_x": now_x, "wait_x": wait_x, "now_x12": r.x_12m})
    w = pd.DataFrame(rows)
    by_m = w.groupby("month")[["now_x", "wait_x"]].mean()
    d = (by_m.wait_x - by_m.now_x)
    mu, t, yr = c.yearly_t(d)
    if "exited_while_waiting" not in w:
        w["exited_while_waiting"] = False
    res = {"n": len(w), "n_exited_while_waiting": int(w.exited_while_waiting.fillna(False).astype(bool).sum()), "share_turned_within_6m": round(float(w.turned.mean()), 3), "median_wait_months": float(w.k.median()),
           "share_already_turned_at_signal": round(float((w.k == 0).mean()), 3),
           "mean_now_x_same_end": round(float(by_m.now_x.mean()), 4), "mean_wait_x": round(float(by_m.wait_x.mean()), 4),
           "wait_minus_now": mu, "t_yearly": t, "by_year": yr,
           "lose30_now": round(float((w.now_x < -0.3).mean()), 3), "lose30_wait": round(float((w.wait_x < -0.3).mean()), 3)}
    # only signals that were NOT already Basing/Recovering at t (the real waiting decision)
    w2 = w[w.k > 0]
    b2 = w2.groupby("month")[["now_x", "wait_x"]].mean()
    mu2, t2, yr2 = c.yearly_t(b2.wait_x - b2.now_x)
    res.update({"not_yet_turned_n": len(w2), "not_yet_turned_now_x": round(float(b2.now_x.mean()), 4),
                "not_yet_turned_wait_x": round(float(b2.wait_x.mean()), 4), "not_yet_turned_wait_minus_now": mu2, "not_yet_turned_t": t2,
                "not_yet_turned_by_year": yr2,
                "not_yet_lose30_now": round(float((w2.now_x < -0.3).mean()), 3), "not_yet_lose30_wait": round(float((w2.wait_x < -0.3).mean()), 3)})
    e.log_variant("R3b T2rerun-Q4 waiting cost (punished)", "V4.4 buy now vs wait for first Basing/Recovering (<=6m), same end date, SPY while waiting", period, res, agent="R3b")
    print(period, "V4.4", res)

# ---- Q5 horizons ----
for period in ["dev", "val"]:
    p = c.load(period)
    p["vol_low"] = p[p.punished].groupby("month").vol_3m.rank(pct=True) <= 0.8  # filter chosen from dev Q2 (see report)
    for setname, m in [("eligible", p.eligible), ("punished", p.punished), ("punished, not top-fifth 3m vol", p.punished & p.vol_low.fillna(False).astype(bool)),
                       ("punished, not Still falling", p.punished & (p.lab_balanced != "Still falling"))]:
        r = {}
        for o, yrs in [("x_6m", .5), ("x_12m", 1), ("x_24m", 2)]:
            s = p[m]
            mm = s.groupby("month")[o].mean()
            r[o] = {"mean": round(float(mm.mean()), 4), "per_year": round(float((1 + mm.mean()) ** (1 / yrs) - 1), 4) if mm.mean() > -1 else None,
                    "median": round(float(s[o].median()), 4), "lose30": round(float((s[o] < -0.3).mean()), 3), "beat_spy": round(float((s[o] > 0).mean()), 3),
                    "t_yearly": c.yearly_t(mm)[1], "n": int(s[o].notna().sum())}
        e.log_variant("R3b T2rerun-Q5 horizon", setname, period, r, agent="R3b")
        print(period, setname, r)
