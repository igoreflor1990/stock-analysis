# R3c: Portfolio simulation rerun on the full panel (delisted companies included)

Agent R3c, 2026-12-21. Protocol: research/3.5_validation_protocol.md (including the section "Companies that stopped
trading"). This reruns R2b (research/3.5/R2b_portfolio.md) with the same pre-listed variants V1–V10, plus V11 = the
current D-054 default exactly as in config.toml. Scripts: research/3.5/scripts/R3c_common.py, R3c_run.py, R3c_diff.py.
278 lines were logged to cache/history/variants_log.jsonl (agent "R3c"). Hold-out signal months (2024+) were not read.

## What changed from R2b
- **Panel.** `evaluate.load` now reads panel_full.pkl, which covers survivors plus 331 companies that stopped trading
  (symbols ending `.DL`). The T3 preparation is cached under new names (`r3c_prep_*.pkl`), so the survivors-only caches
  were not reused.
- **Volatility filter input.** 3-month volatility was recomputed for every symbol from `delisted_panel.daily_prices()`,
  cut at 2023-12-31, using T2's definition. On the 22,380 survivor rows it matches t2_features.pkl exactly (maximum
  difference 0).
- **SPY drawdown** (used for the regime split) comes from the same daily prices, cut at 2023-12-31.
- **Insider buying** covers current-universe companies only: 0 of the 237 CIKs in the insider file are delisted names.
  For delisted names it is therefore set to "not available" (NaN), not 0. As a result, **V6 is a survivors-only test in
  effect**: it held no delisted names.
- **V1 weights.** config.toml now carries the D-054 weights, so V1's equal weights (Intact, Cheap, Quality and Dilution
  25% each) are passed explicitly. Every run with config weights was checked against `pipeline/score.index` (assert).
- **Exit rule** (from the protocol): a delisted name is sold at its last price and the cash sits in SPY for the rest
  of the window. Bankruptcies and unexplained exits take a −30% penalty by default; 0% and −100% are robustness lines.

**V11 vs V9.** These are close but not identical. V9 weights the four computable components 20/20/20/40. V11 uses the
config weights 15/15/15/40, with Expectations dropped because it can't be computed historically. That renormalises to
17.6/17.6/17.6/47.1. Both apply the same two filters: they drop the most volatile fifth of punished names and drop
acquisition-distorted names. On average 97.6% of their names are the same in dev (lists identical in 67% of months)
and 93% in val (21%). Paired difference V11 − V9: +0.0 points dev (t 0.12) and +1.1 val at 12 months.

## Data
| | Dev (2012–2021) | Val (2022–2023) |
|---|---|---|
| Signal months | 120 | 24 |
| Eligible names per month | 179 (R2b: ~139) | 288 |
| Delisted share of eligible rows | 24.5% | 11.1% |
| Gated names per month (mean / median / min) | 41.2 / 35.5 / 10 | 117.5 / 116.5 / 82 |
| Delisted share of gated rows | 29% | 11% |
| Months with ≤ 15 gated names | 3% (R2b: 27%) | 0% |

Exits among eligible delisted rows (dev): 4,863 acquired, 316 taken private, 82 stopped filing, 16 bankruptcy, 3
delisted for an unknown reason. Bad exits are rare among names large enough to be eligible.

## Benchmarks (excess over SPY, averaged over monthly cohorts; default exit penalty)
| | Dev 12m mean / median | Dev beat SPY (yearly t) | Dev knife | Val 12m | Val beat SPY | Dev 24m | Val 24m |
|---|---|---|---|---|---|---|---|
| Equal-weight eligible universe | +4.9 / +6.3 (R2b +6.8) | 71% (1.56) | 15% | −3.7 (R2b −3.7) | 25% | +10.0 (R2b +13.8) | −4.5 |
| All punished names | +2.5 / +1.5 (R2b +4.5) | 55% (0.66) | 23% | −9.7 | 12% | +9.0 | −11.0 |
| All gated names | +2.0 / +1.0 (R2b +4.2) | 55% (0.51) | 23% | −9.1 | 17% | +10.0 | −9.8 |

Adding delisted names lowered every dev level by about 2 points a year (12m) and by about 4 points at 24m for the
universe. In dev 12m, delisted names in the universe averaged −0.1 against +5.8 for survivors.

## Variants, 12-month hold (points vs SPY; default exit penalty)
"vs U" and "vs P" are the cohort minus the universe or minus all punished names, in the same months (yearly-block t in
brackets). "Knife" is the share of holdings losing more than 30% vs SPY. "DL%" is the share of holdings that are delisted
names.

| Variant | Dev mean | Dev median | Dev beat SPY (t) | Dev worst | Dev knife | Dev vs U (t) | Dev beat U | Dev vs P | Dev DL% | Val mean | Val median | Val beat SPY | Val worst | Val knife | Val vs U | Val beat U | Val vs P |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 base top 15 | +1.9 | +0.5 | 53% (0.60) | −33.2 | 19% | −3.0 (−0.93) | 42% | −0.6 | 27% | −11.3 | −10.8 | 21% | −33.2 | 34% | −7.6 | 29% | −1.6 |
| V2 top 10 | +1.5 | −0.2 | 48% (0.42) | −30.1 | 19% | −3.3 (−0.85) | 42% | −0.9 | 23% | −14.5 | −9.0 | 12% | −40.3 | 37% | −10.8 | 25% | −4.8 |
| V3 top 30 | +3.5 | +2.3 | 57% (1.23) | −33.2 | 20% | −1.3 (−0.73) | 45% | +1.1 | 30% | −8.4 | −7.6 | 12% | −26.5 | 30% | −4.7 | 17% | +1.3 |
| V4 Dilution 40% | +2.1 | +1.5 | 56% (0.65) | −33.2 | 18% | −2.7 (−0.79) | 44% | −0.3 | 26% | −7.4 | −6.7 | 33% | −33.0 | 30% | −3.7 | 33% | +2.4 |
| V5 no high vol | +3.0 | +2.5 | 61% (1.04) | −30.6 | 17% | −1.8 (−0.57) | 48% | +0.6 | 28% | −12.2 | −11.4 | 17% | −32.2 | 35% | −8.5 | 29% | −2.4 |
| V6 insider required (2020-07+; survivors only in effect) | −10.0 (18 mo) | −12.8 | 22% | −33.3 | 21% | +1.2 | 50% | +5.3 | 0% | +7.3 | +2.8 | 58% | −13.7 | 21% | +11.0 | 79% | +17.0 |
| ↳ V1 over the same 18 dev months | +2.4 | −2.0 | 44% | −23.7 | 18% | +13.7 | 89% | +17.7 | 12% | (= V1) | | | | | | | |
| V7 excl. acquisition-distorted | +2.0 | +0.5 | 54% (0.68) | −29.8 | 19% | −2.9 (−0.93) | 43% | −0.5 | 25% | −10.2 | −8.7 | 29% | −44.9 | 34% | −6.6 | 42% | −0.5 |
| V9 V4+V5+V7 | +4.5 | +4.3 | 65% (1.67) | −29.8 | 17% | −0.4 (−0.12) | 52% | +2.0 | 25% | −7.9 | −7.0 | 29% | −37.8 | 31% | −4.2 | 33% | +1.8 |
| V10 Dilution only | +3.5 | +1.3 | 53% (1.03) | −33.2 | 18% | −1.4 (−0.42) | 48% | +1.0 | 26% | −1.9 | −3.0 | 46% | −25.3 | 24% | +1.8 | 62% | +7.8 |
| **V11 D-054 default** | **+4.5** | **+4.3** | **65% (1.64)** | −29.8 | **16%** | **−0.3 (−0.11)** | 53% | +2.1 | 25% | **−6.8** | −6.4 | 33% | −34.3 | 30% | **−3.1** | 38% | +2.9 |

V11 turnover: 33% of the list replaced each month (dev), 38% (val).

## Variants, 24-month hold (secondary outcome; V8 = V1 held 24 months)
| Variant | Dev mean | Dev median | Dev beat SPY (t) | Dev knife | Dev vs U (t) | Dev beat U | Val mean | Val median | Val beat SPY | Val knife | Val vs U | Val beat U |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V8 = V1, 24m | +8.3 | +6.6 | 62% (1.81) | 26% | −1.6 (−0.35) | 47% | −26.7 | −29.8 | 12% | 55% | −22.2 | 21% |
| V2 top 10 | +7.0 | +8.2 | 57% (1.47) | 26% | −2.9 (−0.50) | 44% | −30.1 | −31.7 | 17% | 59% | −25.6 | 12% |
| V3 top 30 | +10.8 | +11.9 | 71% (2.22) | 28% | +0.8 (0.29) | 52% | −12.5 | −20.7 | 21% | 51% | −8.1 | 21% |
| V4 Dilution 40% | +8.0 | +6.5 | 67% (1.84) | 25% | −1.9 (−0.38) | 42% | −5.0 | −17.3 | 29% | 50% | −0.5 | 33% |
| V5 no high vol | +11.1 | +9.2 | 68% (2.67) | 23% | +1.1 (0.26) | 52% | −26.6 | −29.8 | 12% | 55% | −22.1 | 17% |
| V6 insider required | −9.6 (18 mo) | −5.9 | 39% | 32% | +10.6 | 72% | −2.4 | −7.4 | 38% | 45% | +2.1 | 33% |
| V7 excl. acquisition | +8.3 | +6.5 | 61% (1.70) | 27% | −1.6 (−0.32) | 43% | −22.1 | −29.2 | 21% | 52% | −17.6 | 21% |
| V9 V4+V5+V7 | +12.8 | +9.0 | 67% (2.76) | 23% | +2.8 (0.56) | 60% | −13.5 | −12.5 | 21% | 48% | −9.0 | 25% |
| V10 Dilution only | +10.6 | +6.3 | 67% (2.21) | 24% | +0.6 (0.14) | 44% | +17.9* | +10.8 | 62% | 42% | +22.4* | 67% |
| **V11 D-054 default** | **+12.8** | +10.7 | **70% (2.84)** | 23% | **+2.9 (0.56)** | 57% | **−13.2** | −13.8 | 25% | 49% | **−8.7** | 33% |

\* MicroStrategy (MSTR), a bitcoin proxy, contributes +23 points of V10's validation 24-month mean on its own (12
cohorts, about +700% excess each). Capped figures are below.

## Paired comparison with V1 (same months; the protocol's decision rule)
| Variant minus V1 | Dev 12m (t, years better) | Val 12m (months better) | Dev 24m (t, years) | Val 24m | Passes rule? |
|---|---|---|---|---|---|
| V2 top 10 | −0.3 (−0.32, 6/10) | −3.1 (38%) | −1.3 (−0.67) | −3.4 | No |
| V3 top 30 | +1.7 (1.02, 6/10) | +2.9 (62%) | +2.4 (1.07) | +14.2 | No (dev t < 2) |
| V4 Dilution 40% | +0.3 (0.53, 6/10) | +4.0 (67%) | −0.3 (−0.30) | +21.7 | No (no dev gain) |
| V5 no high vol | +1.2 (1.93, 6/10) | −0.8 (12%) | +2.8 (1.96, 8/10) | +0.2 | No (slightly worse on val 12m) |
| V6 insider required | −12.4 (18 months, 17% better) | +18.6 (83%) | −5.3 | +24.3 | No (dev window too short and negative) |
| V7 excl. acquisition | +0.1 (0.17, 4/10) | +1.1 (67%) | −0.0 (−0.02) | +4.6 | No (≈ 0) |
| **V9 V4+V5+V7** | **+2.6 (3.03, 8/10)** | **+3.4 (62%)** | **+4.4 (2.19, 9/10)** | **+13.3** | **Yes** |
| V10 Dilution only | +1.6 (2.33, 8/10) | +9.4 (88%) | +2.2 (1.18) | +44.7* | Yes at 12m (dev t 2.33); not at 24m |
| **V11 D-054 default** | **+2.6 (3.71, 8/10)** | **+4.5 (75%)** | **+4.5 (2.39, 9/10)** | **+13.5** | **Yes** |
| V11 minus V9 | +0.0 (0.12) | +1.1 (54%) | +0.1 (0.09) | +0.3 | Same portfolio in practice |
| V10 minus V11 (post-hoc, not pre-listed) | −1.1 (−0.98, 3/10) | +4.9 (88%) | −2.2 (−0.81) | +31.1* (capped +8.6) | No: worse on dev |

With each stock capped at +100%, V11 − V1 holds up: dev 12m +2.6 (t 4.07), dev 24m +3.8 (t 2.91), val 12m +4.5, val
24m +10.4. V10 − V1 is +1.4 (t 2.12) on dev 12m and +8.8 on val 12m.

## Robustness 1: exit penalty for bankruptcies and unexplained exits
Each cell shows mean excess vs SPY / vs universe, in points.

| | Dev 0% | Dev −30% (default) | Dev −100% | Val 0% | Val −30% | Val −100% |
|---|---|---|---|---|---|---|
| V1 12m | +1.9 / −3.0 | +1.9 / −3.0 | +1.9 / −2.9 | −11.2 / −7.6 | −11.3 / −7.6 | −11.6 / −7.7 |
| V11 12m | +4.6 / −0.3 | +4.5 / −0.3 | +4.4 / −0.4 | −6.8 / −3.2 | −6.8 / −3.1 | −6.8 / −2.9 |
| V8 (V1 24m) | +8.5 / −1.6 | +8.3 / −1.6 | +8.1 / −1.7 | −26.6 / −22.2 | −26.7 / −22.2 | −27.1 / −22.3 |
| V11 24m | +13.0 / +2.9 | +12.8 / +2.9 | +12.5 / +2.8 | −13.2 / −8.8 | −13.2 / −8.7 | −13.2 / −8.5 |
| Universe 12m / 24m | +4.9 / +10.1 | +4.9 / +10.0 | +4.8 / +9.7 | −3.6 / −4.4 | −3.7 / −4.5 | −3.9 / −4.7 |

The penalty barely matters. Among eligible names, bad exits are rare: 101 stock-months in dev and 41 in val. The
portfolios held only 2–4 such companies in dev (0–1 in val), under 1% of holdings. Even writing them off entirely moves
any figure by 0.5 points or less.

## Robustness 2: how much the delisted names contribute
| Variant (12m) | Dev share of holdings | Distinct names | Their mean | Survivors' mean | Bad exits held (mean) | Val share | Their mean | Survivors' mean |
|---|---|---|---|---|---|---|---|---|
| V1 | 27% | 56 | −2.0 | +3.5 | 3 (−0.8) | 3% | +5.2 | −11.9 |
| V3 top 30 | 30% | 72 | +0.5 | +6.3 | 4 (+0.3) | 4% | −11.1 | −8.3 |
| V9 | 25% | 55 | +2.2 | +5.7 | 2 (+9.6) | 3% | −6.2 | −8.0 |
| V10 | 26% | 47 | −0.6 | +5.1 | 3 (−0.5) | 4% | −10.3 | −1.5 |
| **V11** | 25% | 55 | +2.1 | +5.8 | 2 (+9.6) | 4% | −15.8 | −6.5 |
| V11, 24m | 25% | 55 | +4.1 | +15.3 | 2 (+2.0) | 4% | −16.6 | −13.1 |
| Universe | 24.5% of rows | | −0.1 | +5.8 | | 11% | −3.8 | −3.7 |

- **Dev.** About a quarter of every portfolio's dev holdings are names that later stopped trading, almost all
  acquired or taken private. V11 held them most often in JNPR (46 cohorts), SINA (31), QLIK, NUAN (20 each), FNSR, CERN,
  CY, XLNX and DATA. On average they did 3–5 points worse than the survivors in the same portfolio. That is why every
  absolute dev level fell by about 2 points against R2b.
- **Ranking.** The relative ranking of variants barely moved, because the delisted names hurt the universe and the
  punished pool about as much as they hurt the portfolios.
- **Val.** Delisted names make up only 3–4% of holdings: most 2022–23 picks are still trading.

## Robustness 3: each stock capped at +100% excess
| | Dev 12m | Dev universe | Dev vs U (t) | Val 12m | Val universe | Val vs U |
|---|---|---|---|---|---|---|
| V1 | +1.1 | +3.3 | −2.2 (−0.72) | −12.6 | −5.8 | −6.8 |
| V9 | +3.6 | +3.3 | +0.3 (0.10) | −9.2 | −5.8 | −3.4 |
| V10 | +2.5 | +3.3 | −0.8 (−0.26) | −3.8 | −5.8 | +2.0 |
| **V11** | **+3.7** | +3.3 | **+0.4 (0.13)** | **−8.1** | −5.8 | **−2.3** |
| V8 (V1, 24m) | +2.9 | +3.8 | −0.9 (−0.28) | −32.7 | −16.6 | −16.0 |
| V11, 24m | +6.7 | +3.8 | +2.9 (0.78) | −22.2 | −16.6 | −5.6 |
| V10, 24m | +5.3 | +3.8 | +1.5 (0.48) | −13.7 | −16.6 | +3.0 |

Capping takes about a point off V11 in dev and about 6 points off at 24 months. Positions relative to the universe are
unchanged: the universe also loses most of its edge over SPY when capped (dev 12m +3.3, 24m +3.8). Validation 24-month
universe figures depend heavily on a few huge winners: uncapped −4.5, capped −16.6.

## Regime split (descriptive; SPY's drawdown from its 12-month high at entry)
| SPY drawdown | Dev months (episodes) | V1 | V11 | Universe | Punished | Val months (episodes) | V11 | Universe |
|---|---|---|---|---|---|---|---|---|
| < 5% | 98 (10) | −0.5 | +2.4 | +3.6 | −0.0 | 7 (2) | −15.6 | −7.0 |
| 5–10% | 18 (10) | +11.4 | +12.5 (78% beat SPY) | +6.5 | +9.8 | 6 (3) | −12.8 | −6.7 |
| > 10% | 4 (2) | +17.6 | +20.2 | +27.5 | +29.9 | 11 (1) | +2.1 | +0.0 |

The pattern is the same as R2b: everything punished rebounds after a market sell-off, but the edge over the universe
isn't consistent across buckets or periods, and there are too few episodes to act on.

## Verdict: does the D-054 default (V11) beat SPY and the equal-weight universe?
| V11 | vs SPY: mean, share of cohorts (yearly t) | vs universe: mean, share of cohorts (yearly t) |
|---|---|---|
| Dev 12m | **+4.5**, 65% (t 1.64; 7 of 10 years positive) | **−0.3**, 53% (t −0.11; 4 of 10 years) |
| Dev 24m | **+12.8**, 70% (t 2.84; 8 of 10 years) | **+2.9**, 57% (t 0.56; 6 of 10 years) |
| Val 12m | **−6.8**, 33% (2022 +4.5, 2023 −18.2) | **−3.1**, 38% |
| Val 24m | **−13.2**, 25% | **−8.7**, 33% |

**Answer.** No. Confidence is medium to high that the default does not beat the equal-weight universe, and low on any
precise number.
- **Dev.** In 2012–2021 it beat SPY by 4.5 points a year (12m) and 12.8 over two years. But that is the tech universe
  beating SPY: the universe itself did +4.9 / +10.0. Against the universe, V11 was flat at 12 months (−0.3, t −0.1)
  and slightly ahead at 24 months (+2.9, t 0.6, 57% of cohorts). Neither is close to the t ≈ 2 bar.
- **Val.** In 2022–2023 it lost to both SPY (−6.8 / −13.2) and the universe (−3.1 / −8.7).
- **What the default does well.**
  - It is reliably better than the round-1 equal-weight index (V1): +2.6 points a year in dev (t 3.7, 8 of 10 years),
    +4.5 in val, and the same after capping or with any exit penalty.
  - It is better than buying every punished name: +2.1 dev, +2.9 val at 12 months.
  - It has the lowest falling-knife rate of the variants: 16% of holdings lose more than 30% vs SPY in dev (universe
    15%, punished 23%), and 30% in val.
- **In plain terms.** It turns "punished tech stocks" from a below-universe group into roughly universe-level returns
  with universe-level tail risk. It does not produce above-market returns once the tech universe's own run against SPY
  is removed.
- **V11 vs V9.** Effectively the same portfolio as R2b's V9 (+0.0 dev, +1.1 val). The D-054 weights are confirmed, not
  improved on.
- **Dilution only (V10).** It now passes the 12-month dev bar against V1 (t 2.33) and was the best variant on
  validation (+9.4 over V1, beating the universe by +1.8 with 62% of cohorts). But it trails V11 on dev (−1.1, t −1.0)
  and its validation 24-month lead is mostly MSTR. Under the decision rule it does not replace V11. It stays the
  strongest single signal and the simplest credible alternative to watch on the hold-out.
- **Insider buying (V6).** Validation is strongly positive again (+18.6 over V1, 83% of months). Its only dev window
  (2020-07..2021-12) is negative, and it is untestable on delisted names. Keep it as a bonus.

## Caveats
- **Survivorship is reduced, not removed.** These names are still missing: tickers later reused (55, e.g. EMC, Dell,
  SanDisk), names Tiingo lacks (104, mostly 2012–13 exits), and partial histories after ticker changes. Bad exits among
  eligible names are very rare in the panel (about 100 stock-months), so a real bankruptcy-heavy tail may still be
  under-represented. The exit-penalty test shows only that the penalty doesn't matter for the names we have.
- **Components missing from the historical index.**
  - Expectations (15 of the live weights) is absent.
  - Cheap has no text peers and no forward yield.
  - Intact has no insider part before 2020-07, and none for delisted names at any time.
- **Few independent observations.** Overlapping cohorts: dev is about 10 independent years, val is 2 years (no t
  possible). With 11 variants, robustness lines and paired comparisons (278 log lines this round), an isolated t ≈ 2 is
  borderline. V11's t 3.7 against V1 is the strongest result, but it measures improvement over V1, not over the
  market.
- **Single-stock influence.** Validation 24-month figures hinge on single stocks (MSTR, META, UI); see the capped
  lines.
- **Data labels.** Industry labels come from today's Yahoo classification (survivors) and SIC codes mapped to Yahoo
  industries (delisted). FX uses month-end Yahoo rates (T3 method).

## Files
- research/3.5/scripts/R3c_common.py: full-panel measures (vol_3m from daily_prices, insider NaN for delisted),
  historical index (asserted equal to score.index under config weights), exit-penalty modes, simulation with
  delisted contribution and cap.
- research/3.5/scripts/R3c_run.py: V1–V11, benchmarks, three exit-penalty modes, +100% cap, regime split
  (`R3C_LOG=1` logs).
- research/3.5/scripts/R3c_diff.py: paired variant − V1, V11 − V9, V11 − benchmarks, post-hoc V10 − V11.
- Raw results (scratch; regenerate with the scripts): /private/tmp/claude-501/s/807778857753/scratchpad/r3c_results.json,
  /private/tmp/claude-501/s/807778857753/scratchpad/r3c_diff.json
