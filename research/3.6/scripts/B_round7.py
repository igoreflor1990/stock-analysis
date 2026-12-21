"""Team B round 7: guards and history length on the P/GP own-history rule (B39), dev only."""
from B_lib import load, run

d = load("dev")
L = d.large
c = d.oh3_l_pgp <= -0.40
qmed = d.groupby("month").q_gp_to_op_assets.transform("median")
run(d, "B48", "market cap/GP own-3y disc <= -0.40 & dilution 3y <= 5%/yr, large", c & (d.d_dil_3y_pa <= 0.05) & L)
run(d, "B49", "market cap/GP own-3y disc <= -0.40, mcap $5-10B", c & (d.mcap >= 5e9) & (d.mcap < 1e10))
run(d, "B50", "market cap/GP own-3y disc <= -0.40 & GP/op assets >= month median, large", c & (d.q_gp_to_op_assets >= qmed) & L)
run(d, "B51", "market cap/GP own-3y disc <= -0.40 (own history >= 12 months), large", (d.oh3m12_l_pgp <= -0.40) & L)
