"""Val for promoted neighbours of A42 (A49, A53, A56) + robustness slices of A42 (logged as 'tournament-robustness')."""
import json
from pipeline import harness as hz
from A_common import run, frame, AGENT, KEYS

L = lambda d: d.large
R = {
 "A49 A42 with dilution <= 5%": lambda d: d.P & L(d) & (d.eps_yoy < 0) & (d.d_dil_1y <= 0.05),
 "A53 A42 with EPS SUE < 0 instead of EPS yoy < 0": lambda d: d.P & L(d) & (d.sue_eps < 0) & d.lowdil,
 "A56 A42 & share of fall on non-earnings days >= 0.5": lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil & (d.share_N >= 0.5),
}
for k, f in R.items():
    run(k, f, period="val")

a42 = lambda d: d.P & L(d) & (d.eps_yoy < 0) & d.lowdil
semis = ["Semiconductors", "Semiconductor Equipment & Materials"]
sw = ["Software—Application", "Software—Infrastructure", "Information Technology Services"]
for per in ["dev", "val"]:
    d = frame(per)
    m = a42(d)
    top = d[m].symbol.value_counts().index[:3].tolist()
    sl = {
        "no delisted": m & ~d.delisted,
        f"without top-3 names {top}": m & ~d.symbol.isin(top),
        "semis only": m & d.industry.isin(semis),
        "software/IT services only": m & d.industry.isin(sw),
        "other industries": m & ~d.industry.isin(semis + sw),
        "first half of period": m & (d.month < ("2017-01-01" if per == "dev" else "2023-01-01")),
        "second half of period": m & (d.month >= ("2017-01-01" if per == "dev" else "2023-01-01")),
    }
    for k, mm in sl.items():
        r = hz.assess(d, mm)
        hz.record(AGENT, f"A42 slice: {k}", per, r, question="tournament-robustness")
        print(f"[{per}] A42 slice {k}: " + json.dumps({x: r.get(x) for x in ["n_events", "n_names", "excess_vs_bench", "median_event_vs_bench", "precision", "t_yearly", "years_positive", "lose30_vs_spy"]}))
    s = d[m]
    print(f"[{per}] names:", s.symbol.value_counts().to_dict())
