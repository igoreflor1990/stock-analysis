# R2b — Portfolio simulation of the historical Opportunity Index

Agent R2b, 2026-12-20. Protocol: research/3.5_validation_protocol.md. Shared scoring: pipeline/evaluate.py, pipeline/score.py.
Scripts: research/3.5/scripts/R2b_*.py. Every variant is logged to cache/history/variants_log.jsonl (agent "R2b").

## Pre-registered design and variants (written before any portfolio was simulated)

**Historical index, built as the live one would be (pipeline/score.py, config.toml [score]):**
- Each month, every measure becomes a percentile rank across that month's eligible universe (`evaluate.eligible`,
  stale balance sheets > 456 days dropped, as in T3); component = weighted mean of available measure percentiles;
  index = weighted mean of available components (score.py logic, called directly).
- Expectations: not computable historically → dropped, weights renormalised (Intact, Cheap, Quality, Dilution 25% each).
- Punished: weight 0, used only as the gate (excess decline ≤ −25%).
- Intact: d_rev_growth, d_gm, d_om (impairments added back), d_oe_m, q_break, billings gap, RPO gap, −receivables gap
  (acquisition rule applied: growth parts blank when distorted); insider_buyers (weight 2) from signal month 2020-07 only
  (purchase file starts 2020; 182-day window; officers/directors, ≥ $25k, non-routine; trades read up to 2023-12-31 only).
- Cheap: EBIT/EV, (FCF − SBC)/EV, their industry-relative gaps (text peers not available historically, so the relative
  part is the industry gap only), and the growth-adjusted EV/GP residual (lower = cheaper). USD conversion and EV as T3
  (SEC debt and cash, month-end FX). Forward yield not available historically.
- Quality: GP ÷ operating assets (weight 3), −gross-margin stdev (weight 1).
- Dilution: −3-year share growth per year; neutral 50 when the listing is too new (config flag).
- Enough-data gate: Intact, Cheap, Quality and Dilution all computable (the four historically computable scored components).

**Portfolio rule:** each month (signal at month-end) buy the top N gated names by index, equal weight, hold 12 months.
Monthly cohorts overlap; each cohort's result = mean 12-month return minus SPY of its names (x_12m).
Benchmarks: SPY (= 0 by construction), all eligible punished names (equal weight), the equal-weight eligible universe.
Reported per variant: mean and median cohort excess, share of cohorts beating SPY / universe / punished, worst cohort,
average share of holdings losing > 30% vs SPY, turnover (share of names replaced month to month), yearly-block t of
the cohort excess and of the gap vs the universe (dev only; val has 2 years).

**Variants (≤ 10, fixed now):**
1. V1 base — top 15, equal component weights, 12-month hold.
2. V2 top 10.
3. V3 top 30.
4. V4 Dilution-tilted — Dilution 40%, Intact / Cheap / Quality 20% each.
5. V5 no high volatility — drop punished names in the top fifth of 3-month volatility (ranked within that month's
   punished names), then top 15.
6. V6 insider buying required — only gated names with ≥ 1 officer/director buyer in the prior 182 days (signal months
   2020-07 onward only; compared with V1 over the same months); top 15 of those (often fewer).
7. V7 exclude acquisition-distorted names, then top 15.
8. V8 24-month hold of V1 (x_24m); all variants also reported at 24 months as a secondary outcome.
9. V9 combination fixed in advance: V4 weights + V5 volatility filter + V7 acquisition exclusion, top 15.
10. V10 simplicity check — top 15 punished names by Dilution alone.

**Regime question (descriptive, not a variant):** signal months split by SPY's drawdown from its trailing 12-month high
at the signal date (< 5%, 5–10%, > 10%); V1 and benchmarks reported in each bucket, with the number of distinct episodes.

**Decision rule:** a variant replaces V1 only if better on development and not worse on validation; with 10 variants,
a yearly t of about 2 is needed to count as evidence.

---

## ⚠️ Read this first: survivors only — every number below is an upper bound

The panel still holds only companies listed today (no delisted names yet). Picks that went bust or were delisted after a
collapse are missing, and those are exactly the "punished" stocks a screen like this buys. A visible symptom: in
development the equal-weight survivor universe beat SPY by +6.8 points a year, which a real 2012 universe would not have.
Treat every "beat SPY" figure as flattered; the **comparisons against the universe and against all punished names**
(same survivorship on both sides) are the fairer reading.

## Results (run 2026-12-20; 70 lines logged to cache/history/variants_log.jsonl, agent "R2b")

**Data.** Development: 120 signal months (2012-01 – 2021-12), 16,622 eligible stock-months, on average 34.9 punished and
30.5 gated names a month (min 7; in 27% of months ≤ 15 gated names, so "top 15" was often most of the pool; in 66% of
months ≤ 30, so top 30 ≈ the whole gated pool). Validation: 24 months (2022–2023), 106 gated names a month on average.
Hold-out signal months not read; validation outcomes run into 2024–25 as `evaluate.load` builds them.
Check: the historical index equals `pipeline/score.index` on every month (asserted in R2b_common.build).

### Benchmarks (average over monthly cohorts; excess = return minus SPY)
| | Dev 12m mean / median | Dev beat SPY | Dev knife | Val 12m mean / median | Val beat SPY | Val knife | Dev 24m | Val 24m |
|---|---|---|---|---|---|---|---|---|
| SPY | 0 | — | — | 0 | — | — | 0 | 0 |
| Equal-weight eligible universe | +6.8 / +7.0 | 80% | 14% | −3.7 / −3.4 | 29% | 29% | +13.8 | −4.3 |
| All punished names | +4.5 / +4.1 | 61% | 23% | −9.9 / −10.4 | 8% | 38% | +12.8 | −10.8 |
| All gated names (punished + enough data) | +4.2 / +2.6 | 56% | 22% | −9.6 / −10.0 | 17% | 37% | +14.5 | −9.9 |

### Variants, 12-month hold (points of excess return vs SPY, averaged over monthly cohorts)
"vs U" / "vs P" = cohort minus universe / minus all punished names, same months (yearly-block t in brackets, dev only).
"Knife" = average share of holdings losing > 30% vs SPY. Turnover = share of the list replaced from one month to the next.

| Variant | Dev mean | Dev median | Dev beat SPY | Dev worst | Dev knife | Dev vs U (t) | Dev vs P | Turnover dev | Val mean | Val median | Val beat SPY | Val worst | Val knife | Val vs U | Val vs P |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **V1 base top 15** | +4.4 | +2.7 | 56% | −26.3 (2018-06) | 18% | −2.4 (−0.88) | −0.1 | 28% | −11.4 | −10.7 | 17% | −33.2 (2023-10) | 35% | −7.6 | −1.5 |
| V2 top 10 | +3.0 | +1.1 | 55% | −31.4 | 19% | −3.7 (−1.05) | −1.4 | 32% | −13.4 | −9.3 | 17% | −40.3 | 37% | −9.7 | −3.5 |
| V3 top 30 | +4.7 | +1.8 | 53% | −35.5 | 20% | −2.1 (−1.07) | +0.2 | 24% | −8.2 | −7.4 | 21% | −28.8 | 31% | −4.5 | +1.6 |
| V4 Dilution 40% | +4.3 | +2.5 | 58% | −26.3 | 18% | −2.4 (−0.82) | −0.1 | 28% | −8.2 | −6.7 | 29% | −33.0 | 31% | −4.5 | +1.7 |
| V5 no high volatility | +6.1 | +3.9 | 55% | −27.5 | 17% | −0.6 (−0.25) | +1.7 | 32% | −12.0 | −11.8 | 17% | −32.2 | 34% | −8.2 | −2.1 |
| V6 insider buying required (2020-07+) | −9.8 (18 mo) | −12.5 | 22% | −33.3 | 21% | +2.1 | +9.0 | 25% | +7.6 | +2.8 | 58% | −13.7 | 20% | +11.4 | +17.5 |
| ↳ V1 over the same months | −2.1 (18 mo) | −8.0 | 28% | −23.5 | 21% | +9.8 | +16.7 | 33% | −11.4 | −10.7 | 17% | −33.2 | 35% | −7.6 | −1.5 |
| V7 excl. acquisition-distorted | +5.0 | +2.6 | 55% | −26.3 | 19% | −1.8 (−0.64) | +0.5 | 27% | −10.7 | −9.6 | 21% | −39.3 | 35% | −7.0 | −0.8 |
| **V9 V4 + V5 + V7** | +6.6 | +4.9 | 61% | −27.5 | 16% | −0.2 (−0.08) | +2.1 | 31% | −8.1 | −7.2 | 33% | −37.3 | 31% | −4.3 | +1.8 |
| V10 Dilution only | +5.2 | +1.2 | 56% | −26.3 | 18% | −1.5 (−0.55) | +0.8 | 28% | −2.0 | −4.3 | 42% | −24.4 | 24% | +1.8 | +7.9 |

V6 holds ~8 names (dev) / ~13 (val) because few gated names had insider buying.

### Variants, 24-month hold (secondary outcome; V8 = V1 held 24 months)
| Variant | Dev mean | Dev median | Dev beat SPY | Dev knife | Dev vs U (t) | Val mean | Val median | Val beat SPY | Val knife | Val vs U |
|---|---|---|---|---|---|---|---|---|---|---|
| **V8 = V1, 24m** | +13.7 | +8.0 | 68% | 26% | −0.1 (−0.01) | −28.3 | −33.5 | 12% | 56% | −24.0 |
| V2 top 10 | +12.1 | +10.4 | 69% | 27% | −1.7 | −30.1 | −29.0 | 12% | 58% | −25.8 |
| V3 top 30 | +14.2 | +8.1 | 65% | 30% | +0.4 | −12.2 | −19.6 | 17% | 51% | −8.0 |
| V4 Dilution 40% | +14.2 | +10.3 | 70% | 26% | +0.4 | −5.7 | −17.3 | 29% | 51% | −1.3 |
| V5 no high volatility | +16.5 | +13.2 | 71% | 24% | +2.7 (0.69) | −27.8 | −32.9 | 12% | 56% | −23.5 |
| V6 insider required | −9.3 (18 mo) | −5.4 | 44% | 31% | +13.8 | −0.6 | −7.4 | 42% | 44% | +3.6 |
| V7 excl. acquisition | +13.8 | +5.4 | 64% | 28% | 0.0 | −23.0 | −31.6 | 17% | 52% | −18.7 |
| V9 V4 + V5 + V7 | +19.1 | +12.9 | 71% | 24% | +5.3 (1.09) | −14.3 | −16.6 | 25% | 50% | −10.0 |
| V10 Dilution only | +17.0 | +11.8 | 69% | 27% | +3.2 (0.89) | +17.2* | +8.3 | 62% | 43% | +21.5* |

\* V10's validation 24-month mean is driven by one stock (MicroStrategy, MSTR, +23 points of the portfolio mean on its
own, a bitcoin proxy). With each stock's excess capped at +100%: V10 −14.4%, V1 −34.3%, universe −17.7%.

### Paired comparison with V1 (same months; the protocol's decision rule)
| Variant minus V1 | Dev 12m (t, years better) | Val 12m (months better) | Dev 24m (t) | Val 24m | Rule: better on dev (t≈2) and not worse on val? |
|---|---|---|---|---|---|
| V2 top 10 | −1.4 (−1.18, 4/10) | −2.1 (38%) | −1.6 (−0.89) | −1.7 | No — worse in both |
| V3 top 30 | +0.3 (0.20, 4/10) | +3.1 (67%) | +0.4 (0.16) | +16.1 | No clear dev gain (≈ the whole gated pool) |
| V4 Dilution 40% | −0.1 (−0.11, 4/10) | +3.1 (62%) | +0.5 (0.60) | +22.7 | No dev gain; better on val |
| V5 no high vol | +1.8 (1.81, 8/10) | −0.6 (17%) | +2.8 (1.66) | +0.5 | No — slightly worse on val 12m |
| V6 insider required | −7.7 (18 months, 28%) | +19.0 (79%) | +2.6 | +27.7 | No — worse on its short dev window; val strongly positive |
| V7 excl. acquisition | +0.6 (1.01, 6/10) | +0.7 (54%) | +0.1 (0.03) | +5.3 | Consistent but tiny; not evidence |
| **V9 V4 + V5 + V7** | **+2.2 (2.41, 8/10)** | **+3.3 (62%)** | **+5.4 (3.39, 9/10)** | **+14.0** | **Yes** (only variant to pass) |
| V10 Dilution only | +0.8 (1.15, 5/10) | +9.3 (88%) | +3.3 (1.78) | +45.5* | Dev t short of 2; val strongly positive |
(Many months the two lists are identical, so "months better" understates; ties count as not better.)

Outlier check (not a variant): capping each stock at +100% excess, V1 dev falls from +4.4 to +3.0 (universe +4.8,
punished +1.8); V9 dev from +6.6 to +4.9. Dev gains are partly a few big rebounds (AMD 2015–16, MU, ETSY 2020, JOYY).

### Q3 Regime: entering after broad market drawdowns (descriptive; SPY vs its trailing 12-month high at entry)
| SPY drawdown at entry | Dev months (episodes) | V1 | Universe | Punished | V1 − universe | Val months (episodes) | V1 | Universe | Punished | V1 − universe |
|---|---|---|---|---|---|---|---|---|---|---|
| < 5% (calm) | 98 (10) | +1.0 | +5.2 | +1.4 | −4.2 | 7 (2) | −17.6 | −6.9 | −12.8 | −10.6 |
| 5–10% | 18 (10) | +16.2 (78% beat SPY) | +8.8 | +13.6 | +7.4 | 6 (3) | −17.4 | −7.4 | −16.4 | −10.0 |
| > 10% | 4 (2: 2018-12; 2020-02..04) | +33.6 (100%) | +34.9 | +38.3 | −1.2 | 11 (1: 2022-04..2023-02) | −4.1 (36%) | +0.3 | −4.4 | −4.4 |

Reading: everything punished does better in absolute terms when bought after a market sell-off (a high-beta rebound),
but the screen's edge over the universe is not consistent across buckets or periods. Three independent >10% episodes in
12 years; no conclusion should rest on this.

## Answers

**Q1 — Did the screen beat SPY and the universe?** On development (survivors only) the base top 15 beat SPY by
+4.4 points a year on average (median cohort +2.7; 56% of cohorts; worst cohort −26%; 18% of holdings lost > 30% vs SPY;
~28% of the list replaced each month). But it **trailed the equal-weight universe by 2.4 points** and did **no better than
buying every punished name** (−0.1). On validation (2022–23) it lost 11.4 points a year to SPY (17% of cohorts beat SPY),
7.6 to the universe and 1.5 to all punished names; the 24-month hold was worse (−28%). Its beating SPY in development is
mostly the survivor tech universe beating SPY, not the index's selection.

**Q2 — Variants.** Only the pre-listed combination **V9 (Dilution 40% + drop the most volatile fifth + drop
acquisition-distorted names)** passes the decision rule: +2.2 points a year over V1 on development (t 2.4, 8 of 10 years;
24-month +5.4, t 3.4) and +3.3 on validation (+14 at 24 months). Even V9 does not beat the universe at 12 months (dev
−0.2, val −4.3). **Dilution alone (V10)** was the best on validation (+9.3 over V1, beating the universe by +1.8) and
mildly better on development (+0.8, t 1.15) — consistent with T3, short of the evidence bar on development. Top 10 is
worse than 15 in both periods (concentration adds noise, not edge); top 30 ≈ the whole gated pool. Insider buying as a
requirement was strongly positive on validation (+19 points vs V1, 79% of months) but negative in its only 18
development months (2020-07..2021-12); 3.5 years of data, untestable before 2020 — keep it as an Intact bonus, not a gate.
Excluding acquisition-distorted names helps slightly and consistently (+0.6 / +0.7), too small to count on its own.

**Q3 — Regime.** Entering after 5–10% market dips was the best development bucket (+16 vs SPY, +7 vs universe), but
the >10% bucket and all of validation show no edge vs the universe. Too few episodes to use.

**Q4 — Honest verdict (confidence: medium that there is no reliable edge yet; low on any precise number).**
On survivors-only data the index, as built historically (without Expectations), **did not beat the equal-weight tech
universe with any consistency and added nothing over picking punished names at random**. Beating SPY in development
came from the survivor universe itself and is an upper bound; validation was clearly negative. A realistic expectation
for the current design is roughly universe-like returns with a higher falling-knife rate — not above-market returns.
What would most improve it, in order of evidence:
1. **Weight toward Dilution and exclude the most volatile punished names** (V9 passed the rule; Dilution is the only
   component consistent across T3 and this test). Confirm on the hold-out only once, at the end of Phase 3.
2. **Add delisted companies** before trusting any absolute figure; expect all levels to fall, Dilution/volatility filters
   (which avoid future failures) probably to look relatively better.
3. **Expectations (estimate revisions)** is the component with the strongest published evidence and the one this test
   could not include; our own snapshots are the only route.
4. Keep insider buying as a bonus and re-test as data accumulates; do not gate on market regime.

## Caveats
- Survivors only (above). Every absolute number is an upper bound; delisted picks would lower V1 more than the universe.
- Expectations (20% of the live index) is absent; Cheap's relative half uses industry only (no text peers); Intact has
  no insider part before 2020-07; Cheap has no forward yield.
- Overlapping 12- and 24-month cohorts: 120 development cohorts are about 10 independent years; validation is 2 years
  (no t-statistic possible). 10 variants plus paired comparisons were tried (70 log lines): an isolated t ≈ 2 is borderline.
- In development the gated pool was small (median 22 names), so "top 15" often selected little; selection mattered more
  in validation (106 names), where it did worse.
- Validation 24-month outcomes for some variants hinge on single stocks (MSTR, META); capped figures given.
- Industry = today's Yahoo label; FX month-end Yahoo rates (T3 method).

## Files
- research/3.5/scripts/R2b_common.py — historical index (calls pipeline/score.component; asserted equal to score.index), gates, simulation
- research/3.5/scripts/R2b_run.py — V1–V10, benchmarks, regime split, outlier check (`R2B_LOG=1` logs)
- research/3.5/scripts/R2b_diff.py — paired variant-minus-V1 comparisons
- Raw results: /private/tmp/claude-501/s/807778857753/scratchpad/r2b_results.json (scratch; regenerate with R2b_run.py)
