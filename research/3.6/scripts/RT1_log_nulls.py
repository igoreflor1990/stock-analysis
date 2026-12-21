"""RT-stats: log the null/permutation summaries for each candidate (one line per candidate, question
'tournament-redteam-null'), so the search-adjusted p-values sit next to the rules in the variants log."""
import json
import RT1_common as c
from pipeline import harness as hz

n1 = json.loads((c.T / "RT1_null_summary.json").read_text())
n2 = json.loads((c.T / "RT1_null2.json").read_text())
n3 = json.loads((c.T / "RT1_null3.json").read_text())
for k in ["BASE", "A42", "A53", "A49", "C24", "C25", "B53", "B39"]:
    r = {"n_events": None, "t_based_unconditional": n1["p"][k],
         **{f"t_based {nm}": n2[nm][k] for nm in n2 if nm.startswith("N")},
         **{f"excess_z {nm}": n3[nm][k] for nm in n3},
         "company_cluster_bootstrap": n2["company_cluster_bootstrap"][k],
         "industry_matched_vs_BASE_complement": n2["industry_matched_vs_BASE_complement"].get(k)}
    hz.record(c.AGENT, f"RT1 null summary {k}", "dev", r, question="tournament-redteam-null")
print("logged")
