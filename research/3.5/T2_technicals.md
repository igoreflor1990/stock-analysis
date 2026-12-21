# T2 — Technicals, Stabilization labels and the falling-knife flag (step 3.5)

Agent T2, 2026-12-20. Rules: research/3.5_validation_protocol.md. Scoring: pipeline/evaluate.py. Scripts: research/3.5/scripts/T2_*.py.

## 0. Variants pre-listed before any test was run

Test sets: **punished** = eligible (evaluate.eligible) and excess_decline ≤ −0.25 (main set); **eligible** = whole universe (context).
Outcome: x_12m (12-month return minus SPY); secondary x_24m and x_6m. Left tail = share of rows with outcome < −30%.
Explore on development (2012–2021), confirm on validation (2022–2023). Hold-out (2024+) never read: daily prices truncated at 2023-12-31.

Derived from daily Yahoo prices (point-in-time, T2_features.py): mom_12_1, mom_6_1, ret_3m, ret_36m, ret_36_12, ma21_vs_ma200,
ma50_slope_21d, price_vs_ma50, new_1m_low_10d, new_12m_low_10d, days_since_low_3m, above_low_3m, vol_3m, vol_3m_vs_1y,
vol_1m_vs_peak6m, updown_vol_50d; rel_ind_3m = 3-month return minus the equal-weight average of other eligible names in the same
industry that month.

**Q1 Momentum vs reversal** (IC, quintile spread, x_12m and x_24m): V1.1 mom_12_1; V1.2 mom_6_1; V1.3 ret_1m; V1.4 ret_36m (3-year return); V1.5 ret_36_12 (3-year return skipping the last year).

**Q2 Stabilization inputs** (IC, quintile spread x_12m, left tail top vs bottom quintile; binary inputs by group):
days_since_low (12m window, panel), above_low (12m), days_since_low_3m, above_low_3m, ma50_slope_20d, price_vs_ma200, ma50_vs_ma200,
ma21_vs_ma200 (agreed input), new_12m_low_10d (binary), new_1m_low_10d (binary), rsi14, vol_spike, vol_3m_vs_1y,
vol_1m_vs_peak6m (agreed "volatility easing" input), updown_vol_50d (accumulation/distribution proxy), rel_ind_3m (agreed input), vol_3m (level, left-tail context).

**Q3 Labels:** L0 = current rules (config [stabilization_labels], Balanced, D-040): Still falling if new 1-month low in last 10
trading days or ma50 21-day slope < −5%; else Recovering if price > ma50, ma50 slope > 0 and ≥ 10% above 3-month low; else Basing
if ≥ 15 trading days since the 3-month low and |ma50 slope| ≤ 2%; else Mixed. Alternatives (max 3):
- A1 falling-knife flag: new 12-month low within the last 10 trading days AND ma50 slope < −5%.
- A2 "Strict" thresholds from D-040 (slope 3%, flat ±1%, basing 20 days, recovering 15%).
- A3 "Loose" thresholds from D-040 (slope 8%, flat ±3%, basing 10 days, recovering 7%).

**Q4 Score vs separate timing:**
- V4.1 composite Stabilization score = monthly percentile-rank average of ma21_vs_ma200 (0.30), ma50_slope_21d (0.10),
  rel_ind_3m (0.30), −vol_1m_vs_peak6m (0.30). Raw IC within punished.
- V4.2 incremental: monthly cross-sectional regression of rank(x_12m) on rank(fundamental proxy) + rank(excess_decline) +
  rank(Stab score); report the Stab coefficient and yearly t. Fundamental proxy = rank average of i_d_rev_growth, i_d_om,
  q_gp_to_op_assets, gross-profit/EV yield (USD reporters), −d_dil_3y_pa (a stand-in for the index, not the index).
- V4.3 blend IC: fundamental proxy alone vs 0.85 × proxy + 0.15 × Stab score.
- V4.4 waiting cost: for every punished row at month t, buy now vs wait until the first month (k ≤ 6) whose L0 label is Basing or
  Recovering (buy at t+6 if it never turns), both measured to the same end date t+k+12, SPY held while waiting.

**Q5 Horizon:** x_6m, x_12m, x_24m (mean, median, left tail, per-year equivalent) for punished set, eligible set, and the punished
set after the best technical filter from Q2/Q3 (chosen on development only).

Survivorship: the panel currently contains only companies still listed today (no delisted rows in development: fwd_*_ended = 0).
Disasters are understated, which flatters "buy the falling knife" results and understates left tails.

---

## Results (run 2026-12-20)

Data: development = 4,201 punished rows (eligible 16,640), 120 months, 274 companies eligible at some point; validation = 2,697
punished rows (eligible 6,212), 24 months. Validation has only two calendar years, so no yearly t-statistic exists there; the
check is "same sign and not worse". 280 variant × period × outcome results are in cache/history/variants_log.jsonl (agent T2).
"Lose >30%" = share of rows whose 12-month return trailed SPY by more than 30 points. Outputs: cache/history/t2_q1q2.csv, t2_q3.csv.

### Q1 Momentum vs reversal (punished set)

| Signal | Dev IC x_12m (t) | Val IC x_12m | Dev IC x_24m (t) | Val IC x_24m | Dev lose>30% bottom/top fifth |
|---|---|---|---|---|---|
| 12-1 month momentum | −0.011 (−0.48) | +0.040 | +0.011 (0.16) | +0.077 | 32% / 36% |
| 6-1 month momentum | 0.000 (−0.03) | +0.026 | +0.011 (0.27) | +0.049 | 33% / 32% |
| 1-month return | 0.000 (0.15) | −0.039 | −0.007 (−0.32) | −0.039 | 33% / 29% |
| 3-year return | +0.015 (0.13) | −0.065 | +0.063 (1.00) | −0.070 | 30% / 36% |
| 3-year return skipping last year | +0.044 (0.59) | −0.078 | +0.084 (1.29) | −0.089 | 35% / 34% |

Whole eligible universe (context): 12-1 momentum IC −0.006 dev but **+0.119 val** (2022–23 winners kept winning; 24m +0.158).

**Reading:** inside the punished set neither momentum (continuation) nor reversal predicts 12- or 24-month outcomes; every
IC is within ±0.09 with dev t below 1.3 and signs flip between periods. The feared "losers keep losing" effect does not show
up *among* punished names (deeper prior losers did no worse), and long-horizon reversal is not visible either. Momentum's
risk shows up at the level of the whole set (punished names trailed the universe in validation, see Q5), not in ranking
within it. **Recommendation: keep 12-1 momentum out of the score (D-011 stands); no reversal input. Confidence: medium.**

### Q2 Stabilization inputs (punished set, x_12m)

| Input | Dev IC (t) | Val IC | Dev Q5−Q1 | Dev lose>30% Q1 / Q5 | Val lose>30% Q1 / Q5 |
|---|---|---|---|---|---|
| days since 12m low | −0.019 (−0.58) | −0.041 | +2.2 pts | 32% / 32% | 33% / 43% |
| above 12m low | −0.038 (−1.04) | −0.117 | +4.2 | 29% / 34% | 27% / 48% |
| days since 3m low | −0.031 (−0.97) | −0.043 | −4.3 | 30% / 28% | 30% / 38% |
| **above 3m low** | **−0.059 (−2.60)** | **−0.115** | −3.4 | 27% / 33% | 28% / 44% |
| 50-day slope (20d) | +0.004 (0.22) | +0.003 | +1.3 | 38% / 30% | 42% / 36% |
| price vs 200-day | −0.020 (−0.53) | −0.001 | 0.0 | 37% / 30% | 41% / 37% |
| 50-day vs 200-day | −0.020 (−0.50) | +0.037 | −0.1 | 34% / 31% | 45% / 37% |
| 21-day vs 200-day (agreed input) | −0.016 (−0.39) | +0.018 | −0.4 | 37% / 31% | 42% / 37% |
| RSI 14 | −0.033 (−1.43) | −0.037 | −2.5 | 30% / 28% | 34% / 39% |
| volume spike (capitulation) | 0.000 (−0.20) | −0.001 | +1.7 | 29% / 32% | 37% / 36% |
| 3m vol ÷ 1y vol (contraction) | −0.038 (−1.53) | +0.015 | −4.2 | 26% / 29% | 40% / 36% |
| 1m vol ÷ 6m peak (agreed "easing") | −0.026 (−0.94) | +0.026 | +2.1 | 27% / 30% | 40% / 36% |
| up/down volume 50d (A/D proxy) | −0.026 (−0.62) | −0.035 | −2.4 | 30% / 28% | 38% / 41% |
| strength vs industry 3m (agreed input) | +0.010 (0.43) | −0.013 | +0.8 | 37% / 30% | 37% / 36% |
| **3-month volatility (level)** | **−0.103 (−1.97)** | **−0.111** | −4.9 | **15% / 43%** | **21% / 43%** |

Binary: new 12-month low in last 10 days (13% of dev rows): −2.7 pts vs rest dev, **+7.8 pts val**; lose>30% 26% vs 29% dev,
33% vs 38% val. New 1-month low in last 10 days (47%): +0.8 dev, +2.3 val; tails equal.

**Reading:**
- None of the four agreed Stabilization inputs predicts the 12-month outcome (all |IC| ≤ 0.026, dev t ≤ 0.94, signs flip in validation).
- The trend inputs (50-day slope, 21/200, price vs 200-day) carry a small, consistent **left-tail** signal: the steepest-downtrend
  fifth has 5–8 points more >30% losers in both periods, but the same names also rebound more, so the average is unchanged.
- **Distance above the 3-month low is the one input that passes t ≈ 2, and it points against the "Recovering" rule**: names
  that have already bounced furthest off their 3-month low did worse (dev IC −0.059, t −2.60; val −0.115) and had fatter left
  tails (dev 27% → 33%, val 28% → 44%). Post-hoc check (not pre-listed): it is partly volatility (rank correlation 0.32) and
  partly the last month's bounce (0.63); after removing volatility it weakens to −0.033 (t −1.77) dev, −0.082 val.
- **3-month volatility is the strongest risk separator**: the most volatile fifth of punished names lost >30% vs SPY 43% of the
  time in both periods vs 15% (dev) / 21% (val) for the calmest fifth; IC −0.10 dev (t −1.97) and −0.11 val; median outcome
  falls monotonically (dev −2% → −21%). Means are less clear (val top fifth −5.5% vs set −9.9%) because high-volatility names
  also have the biggest winners.
- RSI, capitulation volume, accumulation/distribution: nothing (consistent with D-026's "not used").

### Q3 Labels (punished set, x_12m; dev / val)

| Rule set | Label | Share dev | Mean in dev (vs rest, t) | Mean in val (vs rest) | Lose>30% dev in/out | Lose>30% val in/out |
|---|---|---|---|---|---|---|
| L0 Balanced (current) | Still falling | 63% | +3.7% (+0.0, t 0.00) | −9.3% (+3.5) | 29% / 27% | 37% / 39% |
| | Mixed | 13% | +0.9% (−2.4, t −0.42) | −9.4% (+0.7) | 27% / 29% | 33% / 38% |
| | Basing | 8% | +1.7% (−0.6, t −0.14) | −15.4% (−5.6) | 23% / 29% | 38% / 37% |
| | Recovering | 17% | +5.0% (+2.4, t 0.60) | −14.8% (−5.7) | 29% / 28% | 43% / 36% |
| | Basing + Recovering | 25% | +3.6% (+0.8, t 0.35) | −12.7% (−4.0) | 27% / 29% | 42% / 36% |
| A1 falling-knife flag (new 12m low ≤10d & slope < −5%) | knife | 9% | +6.4% (−1.2, t −0.44) | −8.3% (+2.2) | 28% / 29% | 37% / 37% |
| A2 Strict | Basing + Recovering | 19% | +3.5% (+1.6, t 0.56) | −13.6% (−4.9) | 28% / 29% | 44% / 36% |
| A3 Loose | Basing + Recovering | 29% | +4.6% (+1.4, t 0.53) | −12.6% (−4.0) | 26% / 29% | 41% / 36% |

24-month: Balanced Basing+Recovering +3.3 pts dev (t 0.49), −7.3 pts val; A1 knife −8.4 pts dev (t −1.66), **+8.9 pts val**.
Whole eligible universe: labels separate a little in dev (Balanced Recovering +2.6 pts, t 1.69; Strict Recovering +4.5 pts,
t 2.76) but not in validation (+0.4 / +0.2 pts) — the ordinary trend-following effect, which disappears in the punished set.

**Reading:** among punished names the labels do **not** separate outcomes or left tails in either period, under any of the three
threshold sets, and in validation (2022 bear market and 2023) "Still falling" names did *better* than "Basing/Recovering"
ones by 4 points with a smaller left tail. The price-only falling-knife flag (A1) does not identify worse outcomes either.
**Recommendation:** keep the labels as a plain *description* of the chart (useful context, cheap to compute), but (1) state on
the methodology page that they were tested and do **not** predict 12-month results; (2) do **not** let a price-only rule cap the
index: the falling-knife cap should require the estimates part (revisions turning down / negative surprise), which this study
cannot test historically; (3) no change of thresholds (none of A1–A3 beats L0 on dev and val). Confidence: medium-high that
labels lack predictive value here; low on why.

### Q4 Score (weighted) vs separate timing score + flag

- V4.1 composite Stabilization score (21/200 distance 30%, 50-day slope 10%, strength vs industry 30%, volatility easing 30%),
  punished set: IC x_12m +0.013 (t 0.41) dev, −0.012 val; x_24m +0.042 (**t 2.13**) dev, +0.015 val. Lose>30% bottom fifth
  37% vs 25–27% for the other fifths (dev); val 40% vs 34–37%.
- V4.2 incremental: monthly rank regression x_12m ~ fundamentals proxy + depth of fall + Stabilization score: Stabilization
  coefficient −0.005 (t 0.17) dev, −0.063 val. No incremental information.
- V4.3 blend: fundamentals proxy alone IC −0.001 dev / −0.001 val; 0.85 × proxy + 0.15 × Stabilization −0.000 dev / −0.005 val
  (x_24m: +0.068 → +0.072 dev, −0.034 → −0.031 val). The blend changes 15% of the top fifth and adds nothing.
  (The proxy — revenue-growth change, margin change, gross profit ÷ operating assets, gross profit ÷ EV, −dilution — is a
  stand-in, not the Opportunity Index; it is itself near zero here, so this test is weak.)
- V4.4 waiting cost (buy at the signal vs wait until the first month labelled Basing or Recovering, max 6 months, same end date,
  SPY while waiting): dev: 93% turn within 6 months, median wait 2 months; waiting **cost 1.5 pts** (t −1.04; 7 of 10 years
  negative), lose>30% 26.2% → 25.3%. Val: 80% turn, median 3 months; waiting **gained 2.5 pts** (2022 +2.6, 2023 +2.2),
  lose>30% 41.6% → 36.5%.

**Recommendation: keep D-011 design B** (Stabilization score beside the index, weight 0 by default; slider allowed). Evidence: no
incremental IC, blend not better on validation, waiting neither reliably helps nor hurts (−1.5 pts in the 2012–21 bull market,
+2.5 pts in the 2022 bear market). The one consistent use is risk: the least-stable fifth has ~10 pts more >30% losers in dev
(3 pts in val). Confidence: medium.

### Q5 Holding horizon (excess vs SPY; mean of monthly averages)

| Set | Period | 6m mean (median, lose>30%) | 12m | 24m (per year) |
|---|---|---|---|---|
| Eligible universe | dev | +2.8% (+0.8%, 9%) | +6.7% (+1.2%, 17%) | +13.7% (6.6%/yr) (0.0%, 27%) |
| Punished | dev | +1.0% (−3.2%, 18%) | +4.3% (−6.8%, 28%) | +12.6% (6.1%/yr) (−13.7%, 40%) |
| Punished, excluding top-fifth 3m volatility | dev | +1.4% (−2.2%, 16%) | +5.9% (−4.5%, 25%) | +15.2% (7.4%/yr) (−9.1%, 35%), t 2.07 |
| Punished, not "Still falling" | dev | +0.5% | +3.7% (−6.8%, 27%) | +11.2% |
| Eligible universe | val | −2.6% | −3.7% (−8.9%, 29%) | −4.3% (−2.2%/yr) |
| Punished | val | −6.5% (−10.1%, 21%) | −9.9% (−17.5%, 37%) | −10.9% (−5.6%/yr) (−37.6%, 55%) |
| Punished, excluding top-fifth 3m volatility | val | −6.6% (19%) | −11.0% (−16.9%, 36%) | −15.9% (55%) |

**Reading:** per-year excess return of the punished set improves with holding time in both periods (dev +2.1%/yr at 6m →
+4.3% at 12m → +6.1%/yr at 24m; val −12.6% → −9.9% → −5.6%/yr), so the evidence favours judging the screen on 24 months
rather than 6–12. But the typical (median) name trails SPY at every horizon and the mean is carried by a minority of big
winners: 24-month left tail 40% (dev) / 55% (val). The punished set as a whole did **not** beat the eligible universe
(dev −2.4 pts at 12m; val −6.2 pts), so the selection value has to come from the fundamental components, not from the fall.
The best technical filter on dev (drop the most volatile fifth) improved dev means at all horizons but was worse on validation
(−1.1 pts at 12m, −5.0 at 24m) → fails the decision rule as a filter; it does cut the left tail modestly in both.

## Recommendations

1. Technicals stay outside the Opportunity Index (D-011 B confirmed). No momentum, reversal, RSI, volume or A/D inputs.
2. Stabilization labels: keep as description; publish that they don't predict 12-month results; keep Balanced thresholds.
3. The falling-knife cap must be driven by the estimates part; a price-only knife rule (A1) is not supported.
4. Consider (decision for the main session, not adopted here): a **"high volatility" risk label** (top fifth of 3-month
   volatility within punished names) shown beside the score, not capping it — 43% vs 15–21% left tail in both periods,
   but no reliable effect on the average. It likely overlaps with fundamentals (unprofitable, small) — test jointly with the
   Quality/Intact agents before adopting.
5. Reconsider the "Recovering" premise: being ≥10% off the 3-month low is, if anything, a mild negative (IC −0.06, t −2.6 dev;
   −0.12 val), partly a volatility effect.
6. Use 24 months as the main judging horizon for the punished set alongside 12 months.

## Caveats
- **Survivorship:** development contains no delisted companies (fwd_*_ended = 0); only today's survivors. Disasters are
  understated, so left-tail shares are floors and "buy the still-falling name" results are flattered. Re-run when delisted
  prices are added (D-052).
- Overlapping 12- and 24-month windows; yearly t-statistics only on development (10 years); validation is two years dominated
  by the 2022 sell-off and the 2023–25 mega-cap rally (outcomes of val signals extend into 2024–25 by construction; no hold-out
  *signal* months or daily prices after 2023-12-31 were read).
- 280 logged results across ~30 signals: a single |t| ≈ 2 is roughly what chance produces at this count; only results with the
  same sign in validation are emphasised.
- The fundamentals proxy in Q4 is a stand-in; the incremental test should be repeated against the real index once its
  historical version exists.
- Industry labels are today's (Yahoo).
