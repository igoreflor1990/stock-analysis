"""Sealed set: coverage and flag COUNTS for BASE and A42 (D-058). Reads no outcome column (fwd_*, x_*) at all:
the panel is loaded and outcome columns are dropped before anything else happens."""
import numpy as np
import pandas as pd

from pipeline import evaluate as ev, sealed

S = sealed.S
pd.set_option("display.width", 200)

p = pd.read_pickle(S / "panel_sealed.pkl")
p = p[[c for c in p.columns if not c.startswith(("fwd_", "x_"))]]
p = p[(p.month >= "2012-01-01") & (p.month <= "2025-11-30")]          # D-058 signal months
f = pd.read_pickle(S / "A42_features.pkl")
p = p.merge(f[["symbol", "month", "eps_yoy", "eps_qend"]], on=["symbol", "month"], how="left")
p["delisted"] = p.delisted.fillna(False).astype(bool)

print("panel rows (signal months 2012-01..2025-11):", len(p), "companies:", p.symbol.nunique(),
      "| rows of companies that stopped trading:", int(p.delisted.sum()), "companies:", p[p.delisted].symbol.nunique())
e = ev.eligible(p).copy()
print("eligible rows:", len(e), "companies:", e.symbol.nunique(), "| delisted:", int(e.delisted.sum()),
      e[e.delisted].symbol.nunique())

e["P"] = e.excess_decline <= -0.25
e["L"] = e.mcap >= 1e10
e["lowdil"] = e.d_dil_1y <= 0.02
pl = e[e.P & e.L]
print("\neps_yoy coverage: all sealed rows %.3f | eligible %.3f | eligible large %.3f | eligible large punished %.3f"
      % (p.eps_yoy.notna().mean(), e.eps_yoy.notna().mean(), e[e.L].eps_yoy.notna().mean(), pl.eps_yoy.notna().mean()))
print("d_dil_1y coverage: eligible %.3f | eligible large %.3f | eligible large punished %.3f (%d rows)"
      % (e.d_dil_1y.notna().mean(), e[e.L].d_dil_1y.notna().mean(), pl.d_dil_1y.notna().mean(), len(pl)))

base = e.P & e.L & e.lowdil
a42 = base & (e.eps_yoy < 0)
e["year"] = e.month.dt.year
t = pd.DataFrame({
    "elig_large": e[e.L].groupby("year").size(),
    "punished_large": e[e.P & e.L].groupby("year").size(),
    "PL_dil_cov": e[e.P & e.L].groupby("year").d_dil_1y.apply(lambda s: round(s.notna().mean(), 2)),
    "PL_eps_cov": e[e.P & e.L].groupby("year").eps_yoy.apply(lambda s: round(s.notna().mean(), 2)),
    "BASE_rows": e[base].groupby("year").size(),
    "BASE_cos": e[base].groupby("year").symbol.nunique(),
    "BASE_eps_cov": e[base].groupby("year").eps_yoy.apply(lambda s: round(s.notna().mean(), 2)),
    "A42_rows": e[a42].groupby("year").size(),
    "A42_cos": e[a42].groupby("year").symbol.nunique(),
    "A42_delisted_rows": e[a42 & e.delisted].groupby("year").size(),
}).fillna(0)
print("\nBy year (counts only):\n", t.to_string())
print("\nTotals: BASE %d rows / %d companies; A42 %d rows / %d companies (delisted: %d rows / %d companies); "
      "BASE rows with eps_yoy missing %d"
      % (base.sum(), e[base].symbol.nunique(), a42.sum(), e[a42].symbol.nunique(), (a42 & e.delisted).sum(),
         e[a42 & e.delisted].symbol.nunique(), (base & e.eps_yoy.isna()).sum()))
print("A42 by sector (rows / companies):\n", e[a42].groupby("sector").symbol.agg(["size", "nunique"]).to_string())
print("A42 largest single-company share of rows: %.3f (%s)" % (e[a42].symbol.value_counts(normalize=True).iloc[0],
                                                               e[a42].symbol.value_counts().index[0]))
pre = e[a42].symbol.isin([s for s in e.symbol.unique()]) & e[a42].cik.isin(sealed.PREDECESSORS)
print("A42 rows of the 13 predecessor-merged companies:", int(pre.sum()))
e[a42][["symbol", "cik", "month", "mcap", "excess_decline", "d_dil_1y", "eps_yoy", "eps_qend", "delisted", "sector"]] \
    .to_csv("/private/tmp/claude-501/s/807778857753/scratchpad/sealed_a42_rows.csv", index=False)
