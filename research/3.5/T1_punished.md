# T1 — Punished: validation study (step 3.5)

Agent T1, 2026-12-20. Protocol: research/3.5_validation_protocol.md. Scoring: pipeline/evaluate.py.
Scripts: research/3.5/scripts/T1_derive.py (extra trailing price measures), research/3.5/scripts/T1_punished.py (all tests).
Every variant below is logged to cache/history/variants_log.jsonl with agent="T1".

## Pre-listed variants (written before any test was run)

Universe: `evaluate.eligible()` rows only. Develop on 2012–2021 signal months (`load('dev')`), confirm on 2022–2023 (`load('val')`). Hold-out (2024+) not read by any route; the price file is cut at 2023-12-31 right after loading.
Outcome: x_12m (12-month return minus SPY); secondary x_6m, x_24m. Sign convention for measures: every measure is turned into a "punishment" score where **higher = more punished**, so a positive IC means "more punished → better later return".

**Q1 Base rate**
- Q1.1 Default gate (excess_decline ≤ −0.25) vs the rest of the eligible universe, for x_6m, x_12m, x_24m; also by signal year.
- Q1.2 Dose-response: deciles of excess_decline (within each month) vs x_12m.

**Q2 Measure variants** (IC and quintile spread within the eligible universe; IC within the default punished set; and a same-size gate = bottom 30% of the month by each measure)
- (a) excess decline since 12m high, Blume beta [default]
- (b) raw ret_from_high
- (c) excess with beta = 1: ret_from_high − spy_since_high
- (d) ret_12m − spy_12m
- (e) 6-month return minus SPY (derived from prices)
- (f) ret_from_high minus the equal-weight industry return over the same window (derived; industry members = eligible names at the latest month-end)
- (g) proximity to 12m low: above_low (lower = more punished)

**Q3 Gate thresholds** (excess_decline, Blume): −15%, −20%, −25% [default], −30%, −40%, and relative = bottom 30% of the month's eligible universe. Report names per month, mean / median x_12m, share losing > 30% vs SPY, difference vs non-selected, yearly t.

**Q4 Round-trips** (punished and ret_12m > spy_12m): (i) keep with label [current], (ii) exclude. Compare round-trips vs other punished names.

**Q5 Beta**: gate and IC using excess decline with (i) raw 104-week beta (backed out of the Blume figure: raw = (Blume − 1/3) ÷ 2/3, checked against a recomputation from weekly returns), (ii) Blume [default], (iii) beta = 1.0. Also the average beta of each selected set (x_12m is not beta-adjusted, so high-beta selections mechanically gain in up-markets).

**Q6 Extras** (max 3)
- 6a Time since the 12m high (days_since_high) within the punished set: fresh vs stale punishment.
- 6b Speed of decline: excess_decline ÷ months since the high, within the punished set.
- 6c Volatility-scaled decline: excess_decline ÷ annualised 1-year daily volatility (a 30% fall means less for a stock with 80% volatility), as a measure (IC) and as a same-size gate.

## Results

Data: dev = 120 signal months, 16,640 eligible stock-months (72–255 names a month); val = 24 months, 6,212 stock-months (~259 a month). 68 log entries (34 per period). x = 12-month return minus SPY unless stated. "Diff" = selected group minus the rest of the eligible universe, averaged by month. t = yearly-block t-statistic (val has only 2 years, so no t; the two yearly values are shown instead).

**Survivorship caveat (applies to everything):** the panel holds only companies listed today (0 delisted rows so far). Delisted names are mostly crashes, so every "punished" result below is flattered; the true underperformance of punished stocks is very likely larger. The early universe is small (72 names in 2012), so 2012–2014 rows lean on survivors.

### Q1 — Base rate: punished stocks do NOT beat the rest

| Gate −25% | names/mo | mean x | median x | lose >30% | diff vs rest | t |
|---|---|---|---|---|---|---|
| dev x_6m | 35 | +1.0% | −3.2% | 18.1% | −2.5 pts | −1.48 |
| dev x_12m | 35 | +4.3% | −6.8% | 28.4% | −3.3 pts | −1.38 |
| dev x_24m | 35 | +12.6% | −13.7% | 39.7% | −1.8 pts | −0.44 |
| val x_12m | 112 | −9.9% | −17.5% | 37.1% | −11.0 pts (2022 −10.0, 2023 −12.1) | – |
| val x_24m | 112 | −10.9% | −37.6% | 55.2% | −13.2 pts | – |

- Punished names beat SPY on average in dev (+4.3%) only because the whole survivor universe did (+7.7%); their median lost to SPY and they trailed other eligible names in 5 of 10 dev years (worst 2021: −17.7 pts).
- Average Blume beta of the punished set 1.23 (dev) / 1.37 (val) vs ~1.15 for all; the outcome is not beta-adjusted, so in the 2012–2021 bull market high beta flattered them further.
- **Dose-response is negative.** Deciles of excess decline (D1 least → D10 most punished), mean x_12m:
  - dev: 8.6, 7.3, 7.1, 7.5, 7.1, 9.2, 6.8, 5.4, 5.5, **2.7%**; share losing >30%: 9.7% → 30.7%, rising steadily.
  - val: 1.9, 1.3, 2.0, 2.5, 0.5, −5.9, −6.5, −13.1, −11.7, **−8.5%**; share losing >30%: 17.8% → 42.0%.
  - IC of the default punishment score: dev −0.063 (t −1.65, positive in 4 of 10 years), val −0.154 (2022 −0.161, 2023 −0.146). Within the punished set: dev −0.064 (t −1.26), val −0.069.
- Reading: consistent with momentum research (recent losers keep lagging for up to ~12 months). Being punished is a **candidate filter, not a source of return**; the return has to come from the other components picking the right punished names.

### Q2 — Measure variants

Punishment score (higher = more punished); IC across all eligible names; Q5−Q1 quintile spread; IC within the default punished set; and a same-size gate (most punished 30% of each month).

| Measure | dev IC (t) | dev Q5−Q1 | dev IC in punished | dev top-30% mean / lose>30% | val IC | val Q5−Q1 | val top-30% mean / lose>30% |
|---|---|---|---|---|---|---|---|
| (a) excess, Blume [default] | −0.063 (−1.65) | −3.9 | −0.064 | 4.6% / 25.2% | −0.154 | −11.7 | −11.1% / 40.9% |
| (b) raw from high | −0.062 (−1.52) | −3.0 | −0.075 | 4.9% / 25.9% | −0.143 | −9.7 | −10.0% / 41.6% |
| (c) excess, beta 1 | −0.061 (−1.60) | −3.8 | −0.054 | 4.6% / 25.0% | −0.146 | −10.3 | −10.3% / 40.8% |
| (d) 12m vs SPY | +0.001 (0.03) | −4.1 | +0.018 | 5.1% / 18.5% | −0.113 | −16.9 | −9.9% / 38.6% |
| (e) 6m vs SPY | −0.020 (−0.70) | −7.3 | +0.004 | 4.2% / 21.2% | −0.078 | −10.6 | −8.7% / 36.9% |
| (f) excess vs industry | −0.061 (−2.10) | −4.2 | −0.069 (t −2.19) | 4.8% / 23.1% | −0.167 | −11.9 | −11.0% / 40.8% |
| (g) near 12m low | −0.000 (0.00) | −8.6 | +0.038 | 3.8% / 17.4% | +0.028 | −6.8 | −4.9% / 25.6% |

Paired vs default (variant minus default, monthly):

| Measure | IC diff dev (t) | IC diff val | top-30% gate diff dev (t) | gate diff val (months better) |
|---|---|---|---|---|
| (b) | +0.001 (0.25) | +0.011 | +0.4 pts (0.75) | +1.1 (67%) |
| (c) | +0.002 (1.21) | +0.008 | +0.0 (0.05) | +0.8 (67%) |
| (d) | +0.064 (1.34) | +0.041 | +0.5 (0.29) | +1.2 (54%) |
| (e) | +0.043 (1.18) | +0.076 | −0.4 (−0.28) | +2.4 (79%) |
| (f) | +0.002 (0.14) | −0.013 | +0.2 (0.25) | +0.1 (42%) |
| (g) | +0.063 (1.08) | +0.182 | −0.8 (−0.31) | +6.1 (83%), tail −15 pts |

- Every measure has a negative or zero relation with later returns; none is a reliably better selector. No variant beats the default by |t| ≥ 2 on dev.
- (d), (e), (g) are "less bad" in both periods (higher IC than the default) and cut the falling-knife share (dev −7, −4, −8 pts; val −2, −4, −15 pts), but the same-size gate's mean return is not better on dev for (e) and (g). They pick names that have already bounced or fell over a shorter window, so they mix in the Stabilization question.
- (f) industry-relative is the most negative (dev t −2.1): stocks that fell more than their own industry did worst. That supports the agreed choice not to remove the industry move (an industry-wide sell-off is the better kind of punishment).
- Note for the Stabilization agent: within the punished set, being near the 12-month low was **not** worse (IC +0.04 dev, +0.12 val).

### Q3 — Gate threshold

| Gate | dev names/mo | dev mean / median | dev lose>30% | dev diff vs rest | paired vs −25% dev (t) | val names/mo | val mean / median | val lose>30% | paired vs −25% val |
|---|---|---|---|---|---|---|---|---|---|
| −15% | 56 | 5.4% / −2.6% | 23.3% | −2.1 | +1.1 (1.49) | 158 | −7.6% / −13.4% | 33.5% | +2.3 |
| −20% | 45 | 4.9% / −4.3% | 25.6% | −2.8 | +0.6 (1.01) | 133 | −8.6% / −15.0% | 35.2% | +1.3 |
| **−25%** | 35 | 4.3% / −6.8% | 28.4% | −3.3 | – | 112 | −9.9% / −17.5% | 37.1% | – |
| −30% | 27 | 4.0% / −9.0% | 31.1% | −3.5 | −0.3 (−0.51) | 91 | −10.9% / −19.3% | 38.8% | −1.0 |
| −40% | 16 | 2.4% / −13.7% | 35.6% | −4.9 | −2.0 (−1.08) | 60 | −11.8% / −21.6% | 41.3% | −1.9 |
| bottom 30% | 41 | 4.4% / −3.3% | 25.4% | −3.3 | +0.1 (0.12) | 77 | −11.1% / −21.4% | 41.1% | −1.2 |

- Deeper gate = worse outcomes and more falling knives, in both periods, monotonically. Looser gates are slightly better but the gain is not significant (−15%: t 1.49).
- Names per month swing widely with the market (dev 9–127 at −25%; val 80–142). The relative rule fixes the count but gives no better outcomes.

### Q4 — Round-trips (punished, yet beat SPY over 12 months)

- Share of punished: 21% (dev), 8% (val).
- Round-trips vs other punished: dev mean −1.3% vs +4.6% (−5.9 pts, t −0.96), median −23.2%, 44% lose >30%; x_24m −12.5 pts. Val −21.3% vs −10.5% (−10.8 pts), 47% lose >30%.
- Gate with vs without them: excluding improves the gate by +0.8 pts on dev (t 0.71; median −3.3% vs −6.8%; lose>30% 24.2% vs 28.4%), and is −0.4 pts on val (2022 +0.5, 2023 −1.3; lose>30% −0.8 pts).

### Q5 — Beta adjustment

- Raw beta backed out of the Blume figure matches a fresh recomputation from 104 weekly returns (corr 1.000, median abs diff 0.0001).
- Selections overlap 97% (Blume vs raw) and 92% (Blume vs beta 1).

| Beta | dev IC | dev gate mean / lose>30% | paired vs Blume dev (t) | val IC | val gate mean | paired vs Blume val |
|---|---|---|---|---|---|---|
| raw | −0.064 | 4.4% / 28.5% | +0.1 (0.45) | −0.156 | −9.8% | +0.0 |
| Blume [default] | −0.063 | 4.3% / 28.4% | – | −0.154 | −9.9% | – |
| 1.0 | −0.061 | 4.2% / 28.1% | −0.1 (−0.43) | −0.146 | −8.9% | +1.0 |

- The names on which the methods disagree are few (1–8 a month) and switch sign between periods (names in the beta-1 gate but not Blume: dev −4.8 pts vs rest, n=107; val +9.8 pts, n=188, mostly high-beta names in falling markets).

### Q6 — Extras

- 6a Time since the high (within punished): IC +0.025 dev (t 1.01), +0.026 val; older highs slightly better. A high within the last 3 months vs older: dev −4.5 pts, val +4.0 pts. Inconsistent.
- 6b Speed of decline (excess decline per month since the high, within punished): IC **−0.085 dev (t −1.94)**, −0.080 val; dev quintiles 5.6, 5.9, 5.6, 3.7, **0.2%** (fastest = worst); val quintiles flat (−7.1 … −7.2%). Same sign both periods, just under the bar.
- 6c Volatility-scaled decline: IC −0.041 dev (t −1.37), −0.099 val; top-30% gate −0.4 pts vs default on dev (t −0.25), +1.8 on val; falling-knife share −4 pts dev, −7 pts val. Not better on dev.

## Recommendations

| Question | Recommendation | Confidence |
|---|---|---|
| Q1 | Treat Punished as a **gate only**: give the Punished score ~0 weight in the index (or a capped, small one). Deeper punishment predicts worse, not better, 12-month returns (IC −0.06 dev, −0.15 val, and the effect would be stronger with delisted names). | Medium-high on direction; t −1.65 on dev, both val years negative |
| Q2 | Keep (a) excess decline since the 12-month high, Blume beta. No alternative is better by t ≥ 2; (d), (e), (g) look "less bad" and cut falling knives, so they're worth re-testing as **risk filters** together with Stabilization, not as the Punished measure. | Medium |
| Q3 | Keep −25%. Do not tighten (−30%/−40% are worse in both periods). −20% is a defensible loosening (+0.6 pts dev, +1.3 val, ~30% more names) but not significant; the gate's size also matters for list length. | Medium |
| Q4 | Keep round-trips with the label for now, but test the round-trip label as an **amber value-trap flag** at 3.4: they did 6–11 pts worse than other punished names in both periods (not significant: t −0.96). | Low-medium |
| Q5 | Keep Blume. Raw, Blume and beta 1 are interchangeable on this evidence (differences ≤ 0.1 pts dev). | High (that it doesn't matter) |
| Q6 | No change. Pass 6b (fast crash) to the value-trap flag study as a candidate (t −1.94 dev, same sign on val). | Low |

## Limits
- Survivorship: no delisted companies yet; punished-group results are flattered. Re-run when Tiingo delisted prices are in.
- Only 10 dev years and 2 val years; overlapping 12-month windows; two big drawdowns (2018 Q4, 2022) dominate. Val has no t-statistic (2 years).
- Industry index for (f) uses today's industry labels and members eligible at the latest month-end (2011 days use the 2012-01 membership).
- Outcome is vs SPY, not beta-adjusted; punished sets carry higher beta.
- 68 variant results logged across Q1–Q6 and both periods; with that many tries, single |t| < 2 results are expected by chance.
