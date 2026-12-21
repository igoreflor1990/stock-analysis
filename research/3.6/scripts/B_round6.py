"""Team B round 6: entry events (de-duplicated) for the large-cap own-history discount, dev only."""
from B_lib import load, run, entries

d = load("dev")
L = d.large
c39 = (d.oh3_l_pgp <= -0.40) & L
c40 = (d.oh3_l_evgp <= -0.40) & (d.netcash_share < 0.30) & L
run(d, "B45", "ENTRY (12m cooldown): market cap/GP own-3y discount <= -0.40, large", entries(d, c39))
run(d, "B46", "ENTRY (12m cooldown): EV/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large", entries(d, c40))
run(d, "B47", "market cap/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large", (d.oh3_l_pgp <= -0.40) & (d.netcash_share < 0.30) & L)
