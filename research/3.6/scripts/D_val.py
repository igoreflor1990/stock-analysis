"""Team D: the three promoted finalists on val (2022–2023), plus dev/val size breakdown (descriptive)."""
from pipeline import harness as hz
from D_common import load, run, show


def finalists(d):
    P, dil, sr = d.P, d.d_dil_1y, d.sue_rev
    A = P & (dil <= 0.03) & (sr > 0) & (d.yoy_0 > 0)
    return {
        "D22 P & dil<=3% & sue_rev>0 & acc2>0": P & (dil <= 0.03) & (sr > 0) & (d.acc2 > 0),
        "D31 P & dil<=3% & sue_rev>0 & yoy0>0": A,
        "D42 D31 & dgm_q>=-0.02": A & (d.dgm_q >= -0.02),
    }


dv = load("dev")
v = load("val")
show(run(v, finalists(v), "val"))
for nm in finalists(v):
    r = hz.assess(v, finalists(v)[nm]); print(nm, "val by_year", r["by_year"], "top", v[finalists(v)[nm]].symbol.value_counts().head(6).to_dict())
print("\nsize breakdown (excess, precision, n_events, names) dev | val")
for nm in finalists(dv):
    out = []
    for per, d in [("dev", dv), ("val", v)]:
        m = finalists(d)[nm]
        for sz in ["small", "mid", "large"]:
            r = hz.assess(d, m & (d["size"] == sz))
            out.append(f"{per}-{sz}: {r.get('excess_vs_bench')},{r.get('precision')},{r.get('n_events')},{r.get('n_names')}")
    print(nm, " | ".join(out))
print("\nval reference: P alone, P & dil<=3%")
for nm, m in [("P", v.P), ("P&dil", v.P & (v.d_dil_1y <= 0.03))]:
    r = hz.assess(v, m); print(nm, r["excess_vs_bench"], r["precision"], r["n_events"])
