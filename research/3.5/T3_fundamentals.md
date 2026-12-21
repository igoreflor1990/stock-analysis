# T3 — Fundamentals components (Intact, Cheap, Quality, Dilution) — validation study

Agent T3, written 2026-12-20. Protocol: research/3.5_validation_protocol.md. Scoring: pipeline/evaluate.py.
Scripts: research/3.5/scripts/T3_*.py. Every variant below is logged to cache/history/variants_log.jsonl (agent "T3").

## Pre-registered variants (written before any test was run)

Test sets: development (2012-01 – 2021-12) to explore, validation (2022-01 – 2023-12) to confirm. Hold-out never read.
Universe each month = `evaluate.eligible`. Main test set = punished names (excess_decline ≤ −0.25). Context = all eligible.
Outcome x_12m (12-month return − SPY); x_24m secondary for component scores.
Sign convention: every signal is oriented so **higher = better expected** before computing the IC. Measures where lower
is better (receivables gap, EV/GP residual, gross-margin stdev, dilution) are multiplied by −1.
Freshness: rows whose latest balance sheet is more than 456 days old are dropped (the agreed enough-data gate, ~0.1% of rows).

Currency: c_ values are in the filer's reporting currency. Yields are converted to USD with month-end FX from Yahoo
(EURUSD=X, GBPUSD=X, CNY=X, JPY=X, TWD=X, SEK=X, CAD=X, BRL=X, KRW=X, INR=X; data fetched only up to 2023-12).
MPWR's "AFN" unit is a tagging error (US company) and is treated as USD. Robustness: USD filers only.

### Q1 Intact parts
- Change parts (default, D-046 acquisition rule applied): i_d_rev_growth, i_d_gm, i_d_om, i_d_fcf_sbc_m, i_d_oe_m,
  i_q_break, i_billings_growth_gap, i_rpo_growth_gap, −i_receivables_gap.
- Levels: i_rev_growth, i_om_now, i_fcf_sbc_m_now.
- Composites: (a) change composite = mean percentile of the 9 change parts; (b) level composite = mean percentile of 3 levels;
  (c) change + level composite (12 parts).
- Acquisition rule: (A) default — growth parts dropped when acquisition-distorted; (B) no rule — use the `_raw` values;
  plus the outcome of distorted vs non-distorted names (group_outcome).

### Q2 Cheap
- Measures: EBIT/EV; (FCF − SBC)/EV; growth-adjusted EV/GP (residual of log(EV/GP) on revenue growth, fitted each month
  across the eligible universe with GP > 0 and EV > 0; sign flipped). EV/GP tested on negative-EBIT firms and on all firms.
- Comparisons: (U) rank across universe (= raw value within a month); (R) minus the industry median (eligible universe,
  excluding the stock, ≥ 3 others); (B) 50/50 blend of U and R percentiles (the agreed D-049 method minus peers).
- Composite: mean of EBIT/EV and (FCF−SBC)/EV percentiles; for negative-EBIT firms the EBIT/EV slot is replaced by the
  EV/GP-residual percentile (ranked across all firms with GP > 0). Composite tested under U, R, B.

### Q3 Quality
- q_gp_to_op_assets (default) vs q_gp_to_assets (Novy-Marx); −q_gm_stdev.
- Composites: main only; 0.75 main + 0.25 steadiness.

### Q4 Dilution
- −d_dil_3y_pa (default) vs −d_dil_1y vs −d_dil_latest_q_yoy.

### Q5 Component composites and combined score
- Component scores (percentile ranks across the eligible universe each month, averaged within component, parts missing →
  dropped and renormalised): Punished = −excess_decline; Intact = change composite (9 parts); Cheap = composite B;
  Quality = 0.75 main + 0.25 steadiness; Dilution = −d_dil_3y_pa.
- IC of each component; pairwise Spearman correlation of component scores (average of monthly correlations) within punished.
- Weight sets (5, fixed now):
  W1 equal across the 5 components;
  W2 illustrative METHODOLOGY weights with Expectations dropped and renormalised (P10, I20, C25, Q10, D10 → ÷75);
  W3 equal without Punished (Punished already acts as the gate);
  W4 fitted on development: weights ∝ max(0, dev mean IC) of each component — judged on validation only;
  W5 Cheap + Quality only, equal (the two components with the strongest published evidence).

### Q6 Missing data
- (M1) drop the missing part and renormalise (mean of available); (M2) fill missing with neutral 0.5;
  (M3) complete cases only (all components present, as the enough-data gate requires).
  Tested inside Intact (parts) and on the W2 combined score (components).

---

## Results (run 2026-12-20)

**Data used.** Development: 16,622 eligible company-months (274 companies), 4,189 punished (~35 a month).
Validation: 6,211 eligible, 2,696 punished (~112 a month). Hold-out not read.
**Survivorship: survivors only.** The panel has no delisted companies yet (0 rows with a truncated forward window).
This matters most for exactly these tests: companies whose fundamentals broke and then went bust, or expensive
loss-makers that collapsed, are missing — which flatters "deteriorating" and "expensive" names. Takeover targets
(often cheap) are missing too. Re-run when delisted prices are in.

**How to read.** IC = average monthly rank correlation with 12-month return vs SPY (positive = signal oriented
the right way). t = yearly-block t-statistic (development only; validation has 2 yearly blocks, so no t — the
share of positive months is shown instead). Q5−Q1 = average 12-month excess return of the best fifth minus the worst
fifth (equal-weighted per month). "Knife" = share of picks losing > 30% vs SPY. n = company-months.

### Q1 Intact (punished names)
| Part (higher = better) | Dev IC | Dev t | Dev Q5−Q1 | n | Val IC | Val pos. months | Val Q5−Q1 | n |
|---|---|---|---|---|---|---|---|---|
| Revenue-growth change | +0.006 | 0.82 | +3.5 | 3,087 | −0.078 | 21% | −15.6 | 1,881 |
| Gross-margin change | −0.041 | −2.00 | −7.8 | 3,630 | −0.020 | 33% | −3.7 | 2,474 |
| Operating-margin change | −0.018 | −0.51 | −4.9 | 3,817 | +0.002 | 46% | 0.0 | 2,544 |
| FCF−SBC margin change | −0.041 | −0.73 | −4.7 | 3,619 | +0.030 | 62% | +3.5 | 2,344 |
| Owner-earnings margin change | −0.059 | −2.02 | −3.9 | 3,716 | +0.012 | 62% | +2.7 | 2,389 |
| Fresh break (q_break) | +0.069 | 1.51 | +12.4 | 2,609 | −0.001 | 58% | −1.4 | 1,617 |
| Billings growth − revenue growth | **−0.170** | **−4.86** | −19.0 | 2,160 | +0.037 | 75% | +6.8 | 1,363 |
| RPO growth − revenue growth | +0.142 | 0.80 | +16.8 | 599 | −0.057 | 42% | −11.0 | 732 |
| −(Receivables − revenue growth) | −0.011 | 0.68 | −0.7 | 2,892 | +0.029 | 67% | +4.0 | 1,846 |
| Level: revenue growth | −0.018 | −0.21 | +2.5 | 3,889 | −0.054 | 25% | +1.2 | 2,572 |
| Level: operating margin | −0.014 | −0.14 | −10.4 | 3,888 | −0.011 | 42% | −3.7 | 2,632 |
| Level: FCF−SBC margin | −0.022 | −0.18 | −11.1 | 3,709 | −0.004 | 38% | −10.9 | 2,419 |
| **Change composite (9 parts)** | **−0.060** | **−2.35** | −4.3 | 3,911 | −0.005 | 42% | +2.3 | 2,606 |
| Level composite (3) | −0.013 | −0.10 | −3.6 | 3,963 | −0.023 | 25% | −6.2 | 2,661 |
| Change + level (12) | −0.040 | −0.86 | −5.0 | 3,963 | −0.018 | 38% | −0.5 | 2,661 |
| Change composite, no acquisition rule | −0.062 | −2.45 | −5.6 | 3,911 | −0.004 | 58% | +3.0 | 2,606 |

- Change vs level: change − level IC = −0.040 (t −0.90) on dev, +0.016 on val. Neither wins.
- Acquisition rule: composite with rule − without = +0.002 (t 0.39) dev, −0.002 val: **no effect on ranking**.
  But acquisition-distorted punished names did worse: dev −3.3 pts vs other punished names (knife 31% vs 28%),
  val −8.9 pts (knife 40%). All eligible: dev −3.9, val −10.1 pts.
- Billings gap: negative in every development year (−0.07 to −0.34) but positive in validation. Not explained by a
  few outliers (pooled quintile medians fall from −2.8% to −8.1%). Not confirmed → no basis to flip or keep it.
- Post-hoc (not pre-listed, logged as such): composite without billings dev −0.044 (t −1.67), val −0.005; core four
  parts only dev −0.039, val −0.014.
- All eligible (context): change composite dev −0.021 (t −1.16), val +0.031; levels dev +0.022, val +0.097.

**Reading.** Among punished names, "the business got worse" did not predict worse 12-month returns — on development
it predicted slightly *better* returns (t −2.35), on validation nothing. Within punished stocks, recent deterioration
seems already priced in, and margins tend to revert. Survivorship bias pushes in exactly this direction, so the
negative sign is not trustworthy; the absence of a positive effect is the robust finding.
**Recommendation (medium confidence):** do not give Intact a large weight on the strength of this study; treat
it as a value-trap guard (e.g., flags for severe breaks) rather than a ranking signal, and re-test with delisted data.
Keep the acquisition rule (harmless; ranking unchanged) and **test "acquisition-distorted" as a value-trap flag at 3.4**
(−3 to −10 pts in both periods). Change vs level: no change to the agreed "change" design (no evidence either way).

### Q2 Cheap (punished names)
| Measure | Dev IC | Dev t | Dev Q5−Q1 | n | Val IC | Val pos. | Val Q5−Q1 | n |
|---|---|---|---|---|---|---|---|---|
| EBIT/EV — universe | +0.003 | 0.07 | −10.6 | 3,888 | +0.007 | 46% | −6.8 | 2,601 |
| EBIT/EV — vs industry | +0.014 | −0.01 | −7.3 | 3,704 | −0.003 | 42% | −4.6 | 2,580 |
| EBIT/EV — 50/50 blend | +0.001 | 0.08 | −9.7 | 3,888 | +0.000 | 38% | −6.9 | 2,601 |
| (FCF−SBC)/EV — universe | +0.003 | 0.19 | −9.8 | 3,709 | +0.013 | 46% | −5.7 | 2,396 |
| (FCF−SBC)/EV — vs industry | +0.011 | 0.33 | −5.5 | 3,517 | +0.001 | 42% | −10.6 | 2,377 |
| (FCF−SBC)/EV — blend | +0.011 | 0.39 | −9.4 | 3,709 | +0.010 | 50% | −8.4 | 2,396 |
| Growth-adj. EV/GP, all firms | −0.022 | −0.44 | −7.6 | 3,620 | −0.054 | 29% | −14.1 | 2,445 |
| Growth-adj. EV/GP, loss-makers only | −0.094 | −1.76 | −20.1 | 1,097 | −0.080 | 38% | −14.0 | 1,116 |
| Composite U (universe) | +0.019 | 0.39 | −8.0 | 3,950 | −0.026 | 38% | −9.2 | 2,627 |
| Composite R (vs industry) | +0.013 | 0.21 | −5.5 | 3,766 | −0.023 | 42% | −9.3 | 2,606 |
| **Composite B (agreed 50/50)** | +0.016 | 0.38 | −7.0 | 3,950 | −0.023 | 38% | −6.7 | 2,627 |
| Composite B, USD filers only | +0.023 | 0.43 | −6.8 | 3,437 | −0.081 | 25% | −15.8 | 2,322 |

- Comparison: R − U = −0.017 (t −0.72) dev, +0.001 val; B − U = −0.003 (t 0.08) dev, +0.003 val. **Industry-relative
  ranking adds nothing over the plain universe rank**, and costs nothing either.
- Post-hoc (logged): dropping the EV/GP fallback (loss-makers ranked on raw yields, or neutral) was worse on dev
  (−0.011) and better on val (+0.013 to +0.024) → default stays.
- Tails (development, pooled quintiles, cheapest = Q5): median 12-month excess −4.0% (Q5) vs −10.5% (Q1); knife 22%
  vs 36%; but big winners (> +50%) 8.7% vs 15.5%. Cheapness cut the downside and the upside about equally, so the IC
  is ~0 and the mean spread negative (skewed winners among expensive names). Validation: 2022 IC +0.09, 2023 −0.14
  (the 2023 rally rewarded expensive names).
- All eligible (context): composite B dev −0.004, val +0.046.

**Reading.** Over 2012–2023 (a growth-led tech bull market) cheapness did not predict 12-month returns among punished
tech names. It did reduce the falling-knife rate on development. Survivorship (dead expensive companies missing) biases
this against Cheap. **Recommendation (low–medium confidence):** keep the agreed method (B); the comparison choice
does not matter empirically, so the simpler universe-only rank is equally defensible. Do not raise Cheap's weight on
this evidence. EV/GP fallback: keep for now, but it had a negative sign among punished loss-makers in both periods
(dev t −1.76) — revisit with delisted data.

### Q3 Quality (punished names)
| Measure | Dev IC | Dev t | Dev Q5−Q1 | Val IC | Val pos. | Val Q5−Q1 | n dev / val |
|---|---|---|---|---|---|---|---|
| GP ÷ operating assets (default) | −0.038 | −0.61 | −4.6 | +0.041 | 58% | +3.6 | 3,699 / 2,556 |
| GP ÷ total assets (Novy-Marx) | −0.057 | −1.06 | −7.5 | +0.018 | 58% | −4.7 | 3,705 / 2,556 |
| −Gross-margin stdev | +0.025 | 0.47 | −8.2 | +0.026 | 62% | +3.3 | 3,851 / 2,574 |
| 0.75 op-assets + 0.25 steadiness | −0.018 | −0.30 | −1.4 | +0.046 | 62% | +6.3 | 3,857 / 2,621 |
| 0.75 total-assets + 0.25 steadiness | −0.039 | −0.71 | −4.9 | +0.024 | 75% | −1.4 | 3,857 / 2,621 |

- Op-assets − total-assets: +0.020 (t 1.06) dev, +0.023 val → **operating-assets version better in both**.
- Adding steadiness: +0.017 (t 1.72) dev, +0.003 val → helps slightly, not worse on val.
- All eligible (context): op-assets dev −0.001, val +0.032; total-assets dev +0.001, val +0.052.

**Recommendation (medium confidence on the choices, low on the component):** keep GP ÷ operating assets and the
steadiness part (0.75/0.25). Quality itself is roughly zero on development and mildly positive on validation.

### Q4 Dilution (punished names; lower dilution = better)
| Measure | Dev IC | Dev t | Dev Q5−Q1 | Val IC | Val pos. | Val Q5−Q1 | n dev / val |
|---|---|---|---|---|---|---|---|
| **3-year per year (default)** | **+0.105** | 1.75 | +3.2 | **+0.090** | 58% | +3.7 | 3,576 / 2,270 |
| 1-year | +0.059 | 0.80 | −2.6 | +0.133 | 92% | +3.1 | 3,439 / 1,905 |
| Latest quarter vs year ago | +0.065 | 0.98 | +2.3 | +0.038 | 62% | −5.2 | 3,352 / 2,133 |

- 1y − 3y: −0.014 (t −0.21) dev, +0.055 val. Latest-q − 3y: +0.001 dev, −0.016 val.
- 24-month outcome: 3y dev IC +0.143 (**t 2.54**), val +0.046.
- Tails: least-diluting fifth knife 16% vs 35% (dev), 24% vs 43% (val); median 12-month excess −0.8% vs −13.2% (dev).
- All eligible (context): 3y dev +0.053, val +0.103.

**Recommendation (medium–high confidence):** keep the 3-year rate. Dilution is the most consistent fundamental signal
in both periods and the best falling-knife filter here.

### Q5 Components and combined score (punished names)
Component ICs (12 months; 24 months in brackets):
| Component | Dev IC (t) | Dev 24m | Val IC | Val 24m | Knife top fifth vs all, dev / val |
|---|---|---|---|---|---|
| Punished (deeper fall = higher) | −0.067 (−1.35) | **−0.130 (t −3.82)** | −0.069 | −0.078 | 39% vs 28% / 41% vs 37% |
| Intact | −0.060 (−2.35) | +0.022 | −0.005 | +0.007 | 35% vs 28% / 37% vs 37% |
| Cheap | +0.016 (0.38) | +0.061 | −0.023 | −0.083 | 21% vs 28% / 37% vs 37% |
| Quality | −0.018 (−0.30) | −0.005 | +0.046 | +0.036 | 29% vs 28% / 37% vs 37% |
| Dilution | +0.105 (1.75) | +0.143 (t 2.54) | +0.090 | +0.046 | 16% vs 28% / 24% vs 36% |

- **Punished depth works backwards** inside the punished group: the deepest fallers did worst (both periods,
  both horizons; all eligible val −0.153). Momentum beats reversal at 12–24 months here.
- Overlap (average monthly rank correlation of component scores, dev / val): **Cheap~Dilution 0.41 / 0.44**
  (FCF−SBC yield and share issuance both reflect stock pay); Cheap~Quality 0.15 / 0.06; Intact~Quality 0.13 / 0.03;
  Punished~Intact −0.16 / −0.08; Punished~Dilution −0.10 / −0.32; others |r| < 0.1. Only Cheap–Dilution is a material
  overlap (partial double counting of stock pay).

Combined weight sets (pre-listed; W4 fitted on development = 87% Dilution, 13% Cheap):
| Weights | Dev IC (t) | Dev Q5−Q1 | Dev 24m IC | Val IC | Val pos. | Val Q5−Q1 | Knife top fifth dev / val |
|---|---|---|---|---|---|---|---|
| W1 equal 5 | +0.028 (0.64) | −2.6 | +0.043 | +0.058 | 62% | +3.5 | 25% / 33% |
| W2 illustrative (P10 I20 C25 Q10 D10) | +0.016 (0.38) | −5.2 | +0.043 | +0.029 | 50% | −6.4 | 23% / 36% |
| **W3 equal 4, no Punished** | +0.032 (0.66) | −3.3 | +0.078 | **+0.077** | 67% | +3.2 | 22% / 33% |
| W4 dev-IC-weighted | +0.082 (1.38) | −1.2 | +0.113 | +0.070 | 58% | +3.2 | 17% / 27% |
| W5 Cheap + Quality | +0.019 (0.48) | −2.5 | +0.038 | +0.024 | 62% | −0.6 | 20% / 37% |
(All punished: knife 28% dev, 37% val.)

**Reading.** All combined scores are weak (no t ≥ 2). By the protocol rule W1, W3 and W4 each beat the illustrative W2
on development and are not worse on validation. W4's development edge is in-sample; on validation it did not beat the
simple W3. **Recommendation (low–medium confidence):** give Punished **zero weight in the score** (keep it as the gate
and as display); equal weights across the fundamentals components (W3) as the starting default, with Expectations
added on top by research. If one tilt is made, it should be toward Dilution (best in both periods and best knife
filter) — but note its 0.4 overlap with Cheap.

### Q6 Missing data (punished names)
| Treatment | Dev IC (t) | Val IC | n dev / val |
|---|---|---|---|
| M1 drop part + renormalise (W2 score) | +0.016 (0.38) | +0.029 | 4,189 / 2,696 |
| M2 neutral 0.5 (W2 score) | +0.024 (0.55) | +0.028 | 4,189 / 2,696 |
| M3 complete cases only (W2 score) | +0.062 (1.18) | +0.013 | 3,283 / 2,202 |
| Intact M1 | −0.060 (−2.35) | −0.005 | 3,911 / 2,606 |
| Intact M2 | −0.054 (−2.32) | −0.010 | 4,189 / 2,696 |
- M2 − M1: +0.009 (t 1.34) dev, −0.001 val (combined); −0.005 / −0.006 inside Intact.
- Complete cases are 78% (dev) / 82% (val) of punished rows; the excluded incomplete rows earned +3.2% vs −1.0% (dev),
  −9.3% vs −9.8% (val) — no sign that missing data marks worse stocks.
**Recommendation (medium confidence):** keep drop-and-renormalise; neutral fill is equivalent. Complete-case gating
gave a dev gain that reversed on validation — no evidence for or against the agreed enough-data gate on returns.

## Caveats
- Survivors only (no delisted companies yet): biased in favour of deteriorating and expensive names, i.e. against
  Intact and Cheap. Re-run when Tiingo delisted prices are added.
- One growth-led tech bull market plus 2018 Q4 and 2022; development t-statistics rest on 8–10 yearly blocks,
  validation on 2 years (no t possible). Overlapping 12-month windows.
- Variants tried: 276 log lines for T3 (≈ 70 distinct signals × 2 periods × punished/all). With this many, an isolated
  |t| ≈ 2 on development (billings −4.86 aside) is roughly what chance produces; only results consistent across
  both periods are given weight (Dilution; Punished depth negative; acquisition-distorted underperformance).
- Industry = today's Yahoo label (proxy for text peers, not available historically).
- FX: month-end Yahoo rates; ~13% of rows are non-USD filers; USD-only robustness reported for Cheap.
- Expectations (25% in the illustrative weights) could not be tested; the combined results exclude it.

## Files
- research/3.5/scripts/T3_common.py — preparation (FX, EV, yields, EV/GP residual, industry gaps, components)
- research/3.5/scripts/T3_parts.py — Q1–Q4
- research/3.5/scripts/T3_combine.py — Q5–Q6
- research/3.5/scripts/T3_tails.py — quintile medians and tails; post-hoc Intact variants
- research/3.5/scripts/T3_cheap_posthoc.py — post-hoc Cheap without EV/GP fallback
