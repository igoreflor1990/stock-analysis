"""Print T4 results as compact tables (reads research/3.5/T4_results.json)."""
import json
from pathlib import Path
import sys
r = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/claude-501/s/807778857753/scratchpad/r3a_t4_results_full_pen30.json").read_text())
for per in ["dev", "val"]:
    print(f"\n== {per} ==", r[per]["base"], r[per].get("insider_base"))
    print(f"{'flag':52s} {'shr':>5s} {'nm':>4s} | {'mF12':>6s} {'mU12':>6s} {'d12':>6s} {'t':>5s} {'yrs':>5s} {'medF':>6s} {'medU':>6s} {'tlF':>5s} {'tlU':>5s} | {'d24':>6s} {'tlF24':>5s} {'tlU24':>5s} | win")
    for k, v in r[per].items():
        if k in ("base", "insider_base"): continue
        a, b = v["x_12m"], v["x_24m"]
        f = lambda x: f"{x:6.3f}" if x is not None else "   nan"
        print(f"{k[:52]:52s} {v['share_flag']:5.3f} {v['names_flag']:4d} | {f(a['mean_flag'])} {f(a['mean_unflag'])} {f(a['diff'])} {str(a['t_yearly']):>5s} {a['years_flag_worse']:>5s} {f(a['median_flag'])} {f(a['median_unflag'])} {a['tail_flag'] if a['tail_flag'] is not None else float('nan'):5.3f} {a['tail_unflag']:5.3f} | {f(b['diff'])} {b['tail_flag'] if b['tail_flag'] is not None else float('nan'):5.3f} {b['tail_unflag']:5.3f} | {v['winners_removed']}/{v['winners_total']} ({v['share_of_winners_removed']:.2f})")
