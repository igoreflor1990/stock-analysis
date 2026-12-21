"""Team D round 7 (D52–D54), written after val failures (val-informed): large-cap and profitability guards."""
from D_common import run, show
from D_run6 import prep


def rules(d):
    P, dil, sr = d.P, d.d_dil_1y, d.sue_rev
    A = P & (dil <= 0.03) & (sr > 0) & (d.yoy_0 > 0)
    prof = (d.oi_ttm > 0)
    return {
        "D52 P & large & sue_rev>0 & yoy0>0 (no dilution filter)": P & (d["size"] == "large") & (sr > 0) & (d.yoy_0 > 0),
        "D53 D31 & TTM operating income>0": A & prof,
        "D54 D31 & TTM op income>0 & vol not top fifth": A & prof & (d.vol_q_p <= 0.8),
    }


if __name__ == "__main__":
    d = prep("dev")
    show(run(d, rules(d), "dev"))
