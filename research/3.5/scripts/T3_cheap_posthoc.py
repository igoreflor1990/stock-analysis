"""POST-HOC (not pre-listed): Cheap composite without the EV/GP fallback, because the fallback had negative IC among
punished loss-makers in both periods. Logged as post-hoc."""
import pandas as pd

import T3_common as T

for per in ["dev", "val"]:
    p = T.prepare(per)
    def slots(sfx, fallback):
        e = T.pct(p, "ebit_ev" + sfx)
        if fallback == "neutral":
            e = e.where(~(p.u_ebit <= 0), 0.5)
        f = T.pct(p, "fcfsbc_ev" + sfx)
        return pd.concat([e, f], axis=1).mean(axis=1)
    for fb in ["yields_only", "neutral"]:
        p["c_" + fb] = pd.concat([slots("", fb), slots("_ind", fb)], axis=1).mean(axis=1)
        p["c_B"] = T.cheap_composite(p, "B")
        r = T.evaluate_signal(p[p.punished], "c_" + fb, "T3-Q2 cheap", f"POST-HOC cheap B, loss-makers {fb} [punished]", per)
        d = T.ic_diff(p[p.punished], "c_" + fb, "c_B")
        T.ev.log_variant("T3-Q2 cheap", f"POST-HOC diff cheap B {fb} - default B [punished]", per, d, agent="T3")
        print(per, fb, T.fmt(r), "diff vs default", d)
