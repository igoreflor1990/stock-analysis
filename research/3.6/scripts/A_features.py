"""T-news features per (symbol, month), point-in-time (prices up to the month-end, filings dated as filed).

Decomposes the fall from the 12-month high (log return, high -> month-end) into
  earnings-window days (trading days -1..+2 around earnings events) vs other days,
  and each into market (beta x SPY), industry (equal-weight industry ex-stock) and residual parts.
Also: last earnings reaction (CAR -1..+2 vs beta x SPY and vs industry), counts, all-news days (any 8-K/6-K/periodic).
Output: cache/history/tournament/A_features.pkl
"""
import numpy as np
import pandas as pd
from pipeline import harness as hz
from pipeline.delisted_panel import daily_prices
from pipeline.settings import CACHE

OUT = CACHE / "history" / "tournament"
CUT = pd.Timestamp("2023-12-31")


def main():
    d = pd.concat([hz.frame("dev"), hz.frame("val")])
    d = d[d.month <= CUT]
    syms = d.symbol.unique()
    meta = d.groupby("symbol").agg(cik=("cik", "first"), industry=("industry", "last"))
    px = daily_prices()["Adj Close"]
    px = px.loc[:CUT, [s for s in syms if s in px.columns] + ["SPY"]]
    cal = px.index[px["SPY"].notna()]
    px = px.loc[cal]
    lr = np.log(px).diff()
    spy = lr["SPY"].fillna(0.0)
    sret = px.pct_change(fill_method=None)
    # industry equal-weight daily simple return, ex-stock
    ind_lr = {}
    for ind, g in meta.groupby("industry"):
        cols = [s for s in g.index if s in sret.columns]
        R = sret[cols]
        tot, cnt = R.sum(axis=1, min_count=1), R.notna().sum(axis=1)
        for s in cols:
            own = R[s].fillna(0.0)
            n = cnt - R[s].notna().astype(int)
            ex = ((tot.fillna(0.0) - own) / n.replace(0, np.nan))
            ind_lr[s] = np.log1p(ex.fillna(spy.pipe(np.expm1)))
    ev = pd.read_pickle(OUT / "A_events.pkl")
    ev = ev[ev.date <= CUT + pd.Timedelta(days=5)]
    pos_of = pd.Series(np.arange(len(cal)), index=cal)

    def tpos(dates):  # trading-day index of each date (next trading day if not a trading day)
        i = np.searchsorted(cal.values, dates.values.astype("datetime64[ns]"))
        return i[i < len(cal)]

    mon = d[["symbol", "month", "date", "beta"]].copy()
    rows = []
    for s, g in mon.groupby("symbol"):
        if s not in lr.columns:
            continue
        cik = int(meta.loc[s, "cik"])
        e = ev[ev.cik == cik]
        earn = e[e.kind == "e202"].date
        per = e[e.kind == "per"].date
        # fallback: periodic report with no 2.02 in the 45 days before it -> results probably released with it
        if len(earn):
            ok = [not ((earn <= x) & (earn >= x - pd.Timedelta(days=45))).any() for x in per]
            fb = per[np.array(ok, dtype=bool)] if len(per) else per
        else:
            fb = pd.Series([], dtype="datetime64[ns]")
        foreign = len(earn) == 0
        edates = pd.concat([earn, fb]).sort_values().drop_duplicates()
        ep = np.unique(tpos(edates)) if len(edates) else np.array([], int)
        E = np.zeros(len(cal), bool)
        for k in (-1, 0, 1, 2):
            q = ep + k
            E[q[(q >= 0) & (q < len(cal))]] = True
        an = np.unique(tpos(e.date))  # all filings incl. other 8-K / 6-K: news days (0..+1)
        A = E.copy()
        for k in (0, 1):
            q = an + k
            A[q[(q >= 0) & (q < len(cal))]] = True
        r = lr[s].values
        valid = ~np.isnan(r)
        r0 = np.nan_to_num(r)
        m0 = spy.values
        i0 = np.nan_to_num(ind_lr[s].values) if s in ind_lr else m0
        cs = lambda x: np.concatenate([[0.0], np.cumsum(x)])
        C = {"r": cs(r0), "rE": cs(r0 * E), "rA": cs(r0 * A), "m": cs(m0 * valid), "mE": cs(m0 * E * valid),
             "mA": cs(m0 * A * valid), "i": cs(i0 * valid), "iE": cs(i0 * E * valid), "iA": cs(i0 * A * valid),
             "nE": cs(E * valid), "n": cs(valid.astype(float))}
        p = px[s].values
        for row in g.itertuples():
            if row.date not in pos_of.index:
                continue
            t = int(pos_of[row.date])
            lo = max(0, t - 251)
            w = p[lo:t + 1]
            if np.all(np.isnan(w)):
                continue
            h = lo + int(np.nanargmax(w))
            # sums over days h+1..t  -> C[t+1]-C[h+1]
            f = {k: C[k][t + 1] - C[k][h + 1] for k in C}
            b = row.beta if pd.notna(row.beta) else 1.0
            out = {"symbol": s, "month": row.month, "foreign": foreign, "high_pos_days": t - h,
                   "fall": f["r"], "fallE": f["rE"], "fallA": f["rA"],
                   "mktE": b * f["mE"], "mkt": b * f["m"], "mktA": b * f["mA"],
                   "indE": f["iE"], "ind": f["i"], "indA": f["iA"], "nE": f["nE"], "ndays": f["n"]}
            # last earnings events with full window (-1..+2) at or before t
            past = ep[ep + 2 <= t]
            cars, carsi = [], []
            for q in past[-3:][::-1]:
                a_, z = max(q - 1, 0), q + 2
                rr = C["r"][z + 1] - C["r"][a_]
                mm = C["m"][z + 1] - C["m"][a_]
                ii = C["i"][z + 1] - C["i"][a_]
                cars.append(rr - b * mm)
                carsi.append(rr - ii)
            out["car1"] = cars[0] if cars else np.nan
            out["car1_ind"] = carsi[0] if carsi else np.nan
            out["car2"] = cars[1] if len(cars) > 1 else np.nan
            out["car3"] = cars[2] if len(cars) > 2 else np.nan
            out["car1_age"] = (t - past[-1]) if len(past) else np.nan
            # number of earnings events inside the fall window
            out["n_events_in_fall"] = int(((ep > h) & (ep <= t)).sum())
            rows.append(out)
    f = pd.DataFrame(rows)
    f["fallN"] = f.fall - f.fallE
    f["idE"] = f.fallE - f.mktE            # market-adjusted, earnings days
    f["idN"] = f.fallN - (f.mkt - f.mktE)  # market-adjusted, other days
    f["irE"] = f.fallE - f.indE            # industry-relative, earnings days
    f["irN"] = f.fallN - (f.ind - f.indE)  # industry-relative, other days
    f["idA"] = f.fallA - f.mktA            # market-adjusted, any-news days
    f["idNA"] = (f.fall - f.fallA) - (f.mkt - f.mktA)  # market-adjusted, no-filing days
    f.to_pickle(OUT / "A_features.pkl")
    print(f.shape)
    print(f.describe().T[["mean", "50%", "count"]])


if __name__ == "__main__":
    main()
