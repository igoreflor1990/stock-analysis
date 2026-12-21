"""Round 8 (dev): last family check inside the D-056 universe (punished large, low dilution): no-news vs news falls."""
from A_common import run

R = {
 "A58 P & large & dilution <= 2% & share of fall on non-earnings days >= 0.75 (no-news fall)":
     lambda d: d.P & d.large & d.lowdil & (d.share_N >= 0.75),
 "A59 P & large & dilution <= 2% & share of fall on non-earnings days < 0.5 (news-driven fall)":
     lambda d: d.P & d.large & d.lowdil & (d.share_N < 0.5),
}
for k, f in R.items():
    run(k, f)
