"""Team C round 2: large-cap insider variants, stake increase, buyback acceleration, dividends."""
import sys
sys.path.insert(0, "research/3.6/scripts")
from C_common import load, run
d = load("dev")
p, L = d.pun, d.large
run(d, "C11 large & punished & >=1 buyer 6m", L & p & (d.nb182 >= 1))
run(d, "C12 large & punished & >=1 buyer 3m", L & p & (d.nb91 >= 1))
run(d, "C13 large & punished & buyers>=sellers 6m", L & p & (d.nb182 >= 1) & (d.nb182 >= d.ns182))
run(d, "C14 large & >=1 buyer 6m (no gate)", L & (d.nb182 >= 1))
run(d, "C15 punished & buyer & stake increase>=10%", p & (d.nb182 >= 1) & (d.maxinc182 >= 0.10))
run(d, "C16 punished & buyer & stake increase>=25%", p & (d.nb182 >= 1) & (d.maxinc182 >= 0.25))
run(d, "C17 punished & bby>=2% & buyback up >=25% yoy", p & (d.bby >= 0.02) & (d.bby * d.mcap > 1.25 * d.bby_prev * d.mcap))
run(d, "C18 punished & dividend initiated or raised >=10%", p & (d.div_init | d.div_up))
run(d, "C19 punished & buyer & bby>=1%", p & (d.nb182 >= 1) & (d.bby >= 0.01))
run(d, "C20 punished & officer buyer 6m", p & (d.nb_off182 >= 1))
