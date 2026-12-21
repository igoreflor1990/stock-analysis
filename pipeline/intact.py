"""Intact component inputs (D-021, D-022): has the business worsened vs its own past?

Core (percentage-point changes, TTM vs prior TTM):
  revenue growth change, gross-margin change, operating-margin change, owner-earnings-margin change
Fresh-break check: latest quarter's year-on-year revenue growth vs the average of the 3 quarters before.
Early warnings: billings growth vs revenue growth; RPO growth vs revenue growth; receivables growth − revenue growth.
Edge cases (D-046): impairments added back to operating income (restructuring is not); acquisition-distorted
(goodwill jump > 10% of prior assets or cash acquisitions > 10% of prior revenue) → growth-based measures left out
for 4 quarters, margins and cash still count.
"""
from datetime import date, timedelta

from . import sec


def _val(t):
    return t["val"] if t else None


def _largest_oneoff(facts, concept, end):
    """Largest single tag in a one-off category for the TTM ending at `end` (avoids double counting)."""
    best = 0.0
    for tag, sr in sec.series_by_tag(facts, concept).items():
        t = sec.ttm(sr, end)
        if t and t["val"] and abs(t["val"]) > abs(best):
            best = t["val"]
    return best


def compute(facts: dict) -> dict:
    S = {c: sec.series(facts, c) for c in sec.CONCEPTS}
    rev = S["revenue"]
    t0 = sec.ttm(rev)
    if not t0:
        return {"intact_ok": False}
    end = date.fromisoformat(t0["end"])
    e1, e2 = end - timedelta(days=365), end - timedelta(days=730)
    r0, r1, r2 = t0["val"], _val(sec.ttm_near(rev, e1)), _val(sec.ttm_near(rev, e2))
    out = {"intact_ok": True, "data_end": t0["end"], "rev_ttm": r0, "rev_prior": r1}

    def ttm_at(concept, e):
        sr = S[concept]
        return _val(sec.ttm(sr, e.isoformat())) if e == end else _val(sec.ttm_near(sr, e))

    # growth and its change
    out["rev_growth"] = r0 / r1 - 1 if r1 else None
    out["rev_growth_prior"] = r1 / r2 - 1 if r1 and r2 else None
    out["d_rev_growth"] = (out["rev_growth"] - out["rev_growth_prior"]) if out["rev_growth_prior"] is not None else None

    # margins at both dates
    def gp(e):
        g = ttm_at("gross_profit", e)
        if g is None:
            r, c = ttm_at("revenue", e), ttm_at("cost_of_revenue", e)
            g = r - c if r is not None and c is not None else None
        return g

    for label, e, r in [("now", end, r0), ("prior", e1, r1)]:
        if not r:
            continue
        g, oi = gp(e), ttm_at("operating_income", e)
        ocf, sbc, cx = ttm_at("op_cash_flow", e), ttm_at("sbc", e), ttm_at("capex", e)
        da = ttm_at("d_and_a", e)
        oneoff = (_largest_oneoff(facts, "restructuring", (end if label == "now" else None)) if label == "now" else None)
        out[f"gm_{label}"] = g / r if g is not None else None
        out[f"om_{label}"] = oi / r if oi is not None else None
        out[f"fcf_sbc_m_{label}"] = (ocf - sbc - abs(cx)) / r if None not in (ocf, sbc, cx) else None
        out[f"oe_m_{label}"] = (ocf - sbc - abs(da)) / r if None not in (ocf, sbc, da) else None  # maintenance capex ≈ D&A
    for k in ["gm", "om", "fcf_sbc_m", "oe_m"]:
        a, b = out.get(f"{k}_now"), out.get(f"{k}_prior")
        out[f"d_{k}"] = a - b if a is not None and b is not None else None

    # one-off charges (D-046): impairments are added back to operating income; restructuring is not
    def om_adj(e, r):
        oi = ttm_at("operating_income", e)
        if oi is None or not r:
            return None
        sr_end = sec.ttm_near(rev, e)
        imp = _largest_oneoff(facts, "impairment", sr_end["end"]) if sr_end else 0.0
        return (oi + abs(imp)) / r

    out["restructuring_ttm"] = abs(_largest_oneoff(facts, "restructuring", t0["end"]))
    out["impairment_ttm"] = abs(_largest_oneoff(facts, "impairment", t0["end"]))
    out["om_adj_now"], out["om_adj_prior"] = om_adj(end, r0), om_adj(e1, r1)
    if out["om_adj_now"] is not None and out["om_adj_prior"] is not None:
        out["d_om"] = out["om_adj_now"] - out["om_adj_prior"]  # operating-margin change uses the adjusted margin

    # fresh break: latest quarter YoY vs prior 3 quarters' YoY
    qs = []
    for k in range(4):
        qe = end - timedelta(days=91 * k)
        a, b = sec.quarter_value(rev, qe), sec.quarter_value(rev, qe - timedelta(days=365))
        qs.append(a / b - 1 if a and b else None)
    out["q_yoy_latest"] = qs[0]
    prev = [q for q in qs[1:] if q is not None]
    out["q_yoy_trend"] = sum(prev) / len(prev) if len(prev) == 3 else None
    out["q_break"] = qs[0] - out["q_yoy_trend"] if qs[0] is not None and out["q_yoy_trend"] is not None else None

    # early warnings
    def inst(concept, e):
        v = sec.latest_instant(S[concept], e, lookback_days=60)
        return v["val"] if v else None

    dr0, dr1, dr2 = inst("deferred_revenue", end), inst("deferred_revenue", e1), inst("deferred_revenue", e2)
    if None not in (dr0, dr1, dr2) and r1 and r2:
        b0, b1 = r0 + (dr0 - dr1), r1 + (dr1 - dr2)
        out["billings_growth_gap"] = (b0 / b1 - 1) - out["rev_growth"]
    rpo0, rpo1 = inst("rpo", end), inst("rpo", e1)
    if rpo0 and rpo1 and out["rev_growth"] is not None:
        out["rpo_growth"] = rpo0 / rpo1 - 1
        out["rpo_growth_gap"] = out["rpo_growth"] - out["rev_growth"]
        out["rpo_coverage"] = rpo0 / r0
    ar0, ar1 = inst("receivables", end), inst("receivables", e1)
    if ar0 and ar1 and out["rev_growth"] is not None:
        out["receivables_gap"] = (ar0 / ar1 - 1) - out["rev_growth"]

    # acquisitions: goodwill jump vs prior total assets; cash paid for acquisitions vs prior revenue
    gw0, gw1, ta1 = inst("goodwill", end), inst("goodwill", e1), inst("total_assets", e1)
    out["goodwill_jump"] = (gw0 - gw1) / ta1 if None not in (gw0, gw1, ta1) and ta1 else None
    acq = ttm_at("acquisitions_paid", end)
    out["acq_paid_vs_rev"] = abs(acq) / r1 if acq and r1 else 0.0
    # D-046: acquisition-distorted → revenue-growth measures left out (margins and cash still count).
    # The 4-quarter hold is applied in the daily pipeline from the date the flag first appears.
    out["acquisition_distorted"] = bool((out["goodwill_jump"] or 0) > 0.10 or out["acq_paid_vs_rev"] > 0.10)
    if out["acquisition_distorted"]:
        for k in ["d_rev_growth", "q_break", "rpo_growth_gap", "billings_growth_gap", "receivables_gap"]:
            out[f"{k}_raw"] = out.get(k)
            out[k] = None
    return out
