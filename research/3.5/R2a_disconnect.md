# R2a — Disconnect and fall attribution: validation study (round 2)

Agent R2a, 2026-12-20. Protocol: research/3.5_validation_protocol.md. Scoring: pipeline/evaluate.py.
Scripts: research/3.5/scripts/R2a_derive.py (builds the measures), research/3.5/scripts/R2a_test.py (all tests).
Every variant below is logged to cache/history/variants_log.jsonl with agent="R2a".

## Pre-listed variants (written before any test was run)

Test set: `evaluate.eligible()` rows with excess_decline ≤ −0.25 (punished). Develop on 2012–2021 (`load('dev')`),
confirm on 2022–2023 (`load('val')`). Hold-out (2024+) not read by any route: prices are cut at 2023-12-31 right after
loading; SEC facts are filtered with `sec.as_of(date ≤ 2023-12-31)`.
Outcome x_12m (12-month return − SPY); x_24m secondary. Signals oriented so **higher = hypothesis says better**.

Definitions (fixed before testing):
- Peak date = the 12-month-high date (`date − days_since_high`). "At peak" fundamentals = `cheap.statement_inputs`
  on SEC facts as filed on or before the peak date; "now" = the same function as filed by the signal month-end (the
  panel's c_ fields). Same definitions at both ends, so currency and tag choices cancel.
- Fundamental changes since the peak: ΔRev = TTM revenue now ÷ at peak − 1; ΔGP likewise (only if GP at peak > 0);
  ΔOM = operating margin now − at peak (EBIT incl. impairment add-back, D-046); ΔFCF = (OCF − |capex| − SBC) ÷ revenue
  now − at peak. Fundamental composite F = mean within-month percentile of ΔRev, ΔGP, ΔOM, ΔFCF (available parts).
- Attribution of the fall since the high, r = ret_from_high: market part = beta × SPY return since the high; industry part
  = equal-weight return of the stock's industry (members eligible at the month-end before the peak, excluding the stock,
  ≥ 3 others) over the same dates minus SPY; company part = r − market − industry.

**Q1 Disconnect**
- V1 GP disconnect: 1 − (1 + ret_from_high) ÷ (1 + ΔGP)  (how much more the price fell than gross profit; = P/GP
  multiple compression).
- V2 Revenue disconnect: 1 − (1 + ret_from_high) ÷ (1 + ΔRev).
- V3 Rank disconnect: within-month percentile of the fall (−excess_decline) minus percentile of deterioration (1 − F).
- V4 Fundamental side alone: F (fundamentals since the peak improved = higher), within punished names.
- V5 Binary "fundamentals improved while price fell": a newer TTM period was filed since the peak, and ΔRev > 0, ΔGP > 0,
  ΔOM ≥ 0. Group outcome vs other punished names.

**Q2 Attribution**
- V6 Sector-wide share: −(company part ÷ r), with the company share clipped to [0, 1] (higher = more of the fall came
  from market + industry).
- V7 Company-specific part, level: company part (higher = smaller company-specific fall).
- V8 Binary "sector-wide sell-off": market + industry parts explain ≥ 50% of the fall (company share ≤ 0.5). Group
  outcome vs other punished names.

**Q3 Interaction with Dilution (−d_dil_3y_pa)**, using V3 and V6 (fixed now, before seeing results):
- V9 Monthly rank regression of x_12m rank on rank(Dilution) + rank(V3); average coefficient on V3, yearly t.
- V10 Same with V6.
- V11 50/50 average of Dilution and V3 percentiles vs Dilution alone (IC difference, yearly t); 3×3 double sort table.
- V12 Same with V6.

Robustness shown but not counted as variants: subset where a newer TTM period was filed since the peak; correlation
of each signal with the fall depth and with T3's Intact change composite.

---

## Results (run 2026-12-20)

**Data.** Punished eligible stock-months: dev 4,201 (120 months, ~35/month), val 2,697 (24 months, ~112/month).
Peak-date fundamentals found for 91% of rows (missing: peak before the first XBRL filing, mostly recent listings and
some 20-F filers). Cleaning rule: 49 rows (11 companies, e.g. MOMO's USD→CNY switch, NEGG's reverse merger) where the
reporting currency changed or TTM revenue moved more than 3x inside the window get no fundamental comparison.
A newer TTM period had been filed since the peak in 83% (dev) / 87% (val) of rows; in the rest the fundamental change
is zero by construction (robustness on the new-period subset below). Industry index: median 19 other members.
**Survivors only** (no delisted companies yet): see caveats.

How to read: IC = average monthly rank correlation with the 12-month return vs SPY, within punished names; t = yearly
block t (dev only; val has 2 years, so the two yearly values are shown). Q1…Q5 = mean 12-month excess return by fifth
(Q5 = highest signal = the hypothesis' best). Knife = share losing > 30% vs SPY in the bottom / top fifth.

### What the falls were made of
| | dev | val |
|---|---|---|
| Average fall since the 12-month high | −32.6% | −47.9% |
| Market part (beta × SPY since the high) | **+9.9%** | −3.5% |
| Industry part (equal-weight industry − SPY) | −3.6% | −16.3% |
| Company-specific part | −38.8% | −28.1% |
| Median company-specific share of the fall | 100% | 59% |
| Punished names whose fall was mostly sector-wide (V8) | 6.8% (272 rows) | 43.2% |
In 2013–2021 almost every punished tech stock fell while the market rose: the falls were company-specific. Only 2022
(and partly 2012) was a broad sector sell-off (2022 median company share 35%; 2023 98%). The test therefore has
essentially **one** sector-wide episode.

### Q1 Disconnect — the hypothesis fails in both periods
| Variant (higher = price fell more than the business) | Dev IC (t) | Dev quintiles Q1→Q5 | Dev Q5−Q1 | Dev knife bottom/top | Val IC (2022, 2023) | Val Q5−Q1 | Val knife bottom/top |
|---|---|---|---|---|---|---|---|
| V1 GP disconnect | **−0.098 (−1.91)** | 10.4, 3.2, 4.5, 4.0, −1.2 | −11.6 | 21% / 43% | −0.075 (−0.094, −0.057) | −3.1 | 29% / 44% |
| V2 Revenue disconnect | −0.072 (−1.46) | 4.6, 4.3, 3.3, 5.9, −1.9 | −6.5 | 21% / 41% | −0.067 (−0.089, −0.045) | +0.8 | 28% / 41% |
| V3 Rank disconnect | −0.089 (−1.72) | 3.5, 8.1, 7.7, 0.8, −3.7 | −7.2 | 21% / 41% | −0.087 (−0.095, −0.079) | −5.1 | 30% / 45% |
| V4 Fundamentals since peak (F) | −0.002 (−0.16) | 5.4, 0.6, 2.8, 5.4, 1.9 | −3.5 | 26% / 32% | −0.034 (−0.036, −0.032) | +0.4 | 36% / 38% |
24 months: V1 −0.123 (t −1.88) dev / −0.091 val; V2 −0.126 (t −2.06) / −0.073; V3 −0.115 (t −2.17) / −0.088; V4 +0.011 / −0.026.

- **Why it fails:** every disconnect measure is mostly the size of the fall (average monthly rank correlation with
  fall depth 0.60–0.82), and fall depth predicts *worse* returns (T1). The fundamental side adds nothing: in a monthly
  rank regression of returns on fall depth and F together, F's coefficient is −0.001 (t −0.07) dev and −0.019 val,
  while depth stays negative (−0.103, t −2.11 dev; −0.090 val). The same holds on rows with a new TTM period filed
  since the peak (V1 −0.121, t −1.98; V3 −0.122, t −2.45 dev; V3 −0.095 val).
- So "the price fell 40% while gross profit grew 10%" was not a buy signal in 2012–2023: such stocks did **worse** than
  punished stocks whose price and fundamentals fell together, and had twice the falling-knife rate (41–45% vs 21–30%).
- V4 (F) correlates 0.56–0.66 with T3's year-on-year Intact change composite, and like it shows no value.

| V5 "fundamentals improved while price fell" (new period, revenue ↑, GP ↑, op. margin not ↓) | Dev | Val |
|---|---|---|
| Share of punished rows | 34% | 35% |
| 12m: mean in vs other punished | +4.5% vs +1.8% (**+2.7 pts, t 0.46**) | −7.5% vs −11.9% (+4.4; 2022 +7.7, 2023 +1.1) |
| 12m: lose > 30% in vs out | 29.8% vs 28.0% | 36.2% vs 38.7% |
| 24m: mean diff (median in vs out) | +19.2 pts, t 2.2 (−9.4% vs −16.1%) | +9.7 pts (−34.7% vs −41.0%) |
Positive in both periods but small and noisy at 12 months (dev t 0.46; 2012–2015 negative, 2016–2020 positive); the
24-month mean is driven by a few big winners. Not strong enough for the score.

### Q2 Attribution
| Variant (higher = hypothesis' better) | Dev IC (t) | Dev quintiles Q1→Q5 | Dev Q5−Q1 | Dev 24m IC (t) | Dev knife bottom/top | Val IC (2022, 2023) | Val Q5−Q1 | Val 24m IC | Val knife bottom/top |
|---|---|---|---|---|---|---|---|---|---|
| V6 Sector-wide share of the fall | −0.016 (−0.10) | 1.7, 6.2, 4.2, 2.9, 4.5 | +2.8 | +0.008 (0.58) | 26% / 36% | +0.095 (0.135, 0.056) | +9.0 | +0.097 | 41% / 32% |
| V7 Company-specific part (smaller fall = higher) | **+0.051 (1.73)** | 0.3, 3.0, 1.5, 7.3, 7.4 | **+7.0** | **+0.138 (4.42)** | **39% / 29%** | **+0.107 (0.157, 0.057)** | +5.2 | +0.111 | **43% / 30%** |

| V8 "Sector-wide sell-off" label (company share ≤ 50%) | Dev | Val |
|---|---|---|
| 12m: in vs other punished | −0.0% vs +5.0% (**−5.0 pts, t −0.91**) | −6.0% vs −16.3% (**+10.3 pts**; 2022 +14.8, 2023 +5.8) |
| 12m: lose > 30% in vs out | 35.7% vs 28.0% | 29.0% vs 43.1% |
| 24m: diff | −12.2 pts (t −2.11) | +38.7 pts |

- **Share-based measures (V6, V8) fail the protocol rule:** negative or zero on development, strongly positive on
  validation. Development had almost no sector-wide sell-offs (272 rows), so the share is mostly noise there; 2022 is
  a single episode. Can't be distinguished from luck.
- **V7, the size of the company-specific part, is positive in both periods and both horizons**: the punished names
  with the smallest company-specific fall beat those with the largest by 7.0 pts (dev) and 5.2 pts (val) a year, and
  had ~10 pts fewer falling knives (29% vs 39% dev, 30% vs 43% val). Dev 12-month t 1.73 (6 of 10 years positive) —
  below the t ≈ 2 bar; 24-month t 4.42 (overlapping 24-month windows overstate this t).
- V7 is essentially T1's measure (f) "fall vs own industry" (rank correlation 0.95–0.98); this confirms T1's
  observation with beta adjustment and a leave-one-out industry index.
- Post-hoc (not pre-listed): controlling for fall depth, V7 keeps a positive coefficient (+0.047, t 1.18 dev; +0.080
  val; 24m +0.107, t 1.54 / +0.085), while depth itself goes to ~0 (−0.011 dev, −0.024 val). Read: **what hurts is the
  company-specific part of a fall, not the fall as such.** Separately, a larger *industry* fall (depth held fixed)
  goes with better returns in both periods (dev −0.050, t −1.48; val −0.073 on "industry fell less") — the direction
  the hypothesis predicts, but under the bar.

### Q3 Interaction with Dilution
| Variant | Dev | Val (2022, 2023) |
|---|---|---|
| V9 rank regression: coefficient on V3 (disconnect) next to Dilution | −0.098 (t −1.65) | −0.065 (−0.047, −0.083) |
| V10 rank regression: coefficient on V6 (sector share) next to Dilution | −0.041 (t −0.38) | +0.106 (0.152, 0.060) |
| V11 IC of 50/50 Dilution + V3 minus IC of Dilution alone | **−0.123 (t −2.10)** | −0.089 |
| V12 IC of 50/50 Dilution + V6 minus Dilution alone | −0.022 (t 0.03) | +0.038 |
Dilution alone (reference): IC +0.105 (t 1.75) dev, +0.090 val.

- Disconnect **hurts** Dilution (it dilutes a working signal with a fall-depth signal). Sector share adds nothing on dev.
- Post-hoc with V7 (not pre-listed, so not a decision basis): coefficient on V7 next to Dilution +0.061 (t 1.38) dev,
  +0.099 val; 24m +0.126 (t 2.63) / +0.121. 50/50 Dilution + V7 vs Dilution alone: +0.015 (t 0.44) dev, +0.053 val;
  24m +0.045 (t 1.43) / +0.075. The combined score's top fifth had 18% (dev) / 25% (val) falling knives vs 40% / 43% in
  its bottom fifth. V7 and Dilution are nearly independent (rank correlation −0.01 dev, +0.15 val).

## Recommendations
| Question | Recommendation | Confidence |
|---|---|---|
| Q1 Disconnect (V1–V4) | **Do not add a disconnect measure** to the index. It is mostly fall depth, which predicts worse returns; the fundamental-change side is ~0 once depth is held fixed. Consistent with T3 (Intact change parts no value). | Medium-high (same sign in all 12 dev+val checks; with delisted names depth should look even worse) |
| Q1 V5 "improved while falling" | Not in the score. Acceptable as a descriptive label on the stock page ("fundamentals up since the high") — +2.7 / +4.4 pts, not significant. | Low |
| Q2 Sector-wide share / label (V6, V8) | **Not adopted**: fails on development (one real sector sell-off in the sample, 2022). Show the market / industry / company split of each fall as context on the stock page; it is the plain-English answer to "why did it fall?" and feeds the sentiment module. | Medium (that it can't be validated yet) |
| Q2 Company-specific part (V7) | Best candidate from this round. Pre-register a round-3 test of **V7 as the scored measure inside Punished** (replacing raw depth, which already has zero weight) or as an **amber value-trap flag** for the largest company-specific falls (bottom fifth: 39–43% knives vs 29–30%). Not adopted now: dev 12m t 1.73 < 2, and its interaction with Dilution was post-hoc. | Low-medium (positive in both periods and horizons; survivorship should strengthen it, since delistings are mostly company-specific crashes) |
| Q3 | Don't combine disconnect with Dilution (V11 −0.123, t −2.10). Test Dilution + V7 as a pre-registered pair in round 3. | Medium |

## Caveats
- **Survivors only.** Delisted companies (mostly company-specific collapses with broken fundamentals) are missing.
  Expected effect: V7 and the depth effect get stronger; F (fundamentals since the peak) might gain some value,
  because the worst deteriorations are the ones missing. Re-run when Tiingo delisted prices are in.
- One sector-wide sell-off (2022) in the whole sample; development (2012–2021) punished names fell mostly while SPY
  rose. Attribution results lean on very few independent episodes.
- Industry = today's Yahoo label; industry index = equal-weight buy-and-hold of names eligible at the month-end before
  the peak (2012-01 membership for 2011 peaks), excluding the stock; ≥ 3 others required (96% dev, 99% val coverage).
- "As filed at the peak" uses SEC facts filed on or before the peak date; 7% of rows have no newer period since the peak.
- 24-month t-statistics use overlapping windows and overstate certainty.
- Variants: 12 pre-listed (24 log lines, dev + val) + 2 robustness + 14 post-hoc lines, all agent "R2a". The post-hoc
  V7 results are descriptive and must be re-tested as pre-listed variants before any adoption.

## Files
- research/3.5/scripts/R2a_derive.py — peak-date fundamentals (SEC as filed), industry window returns, attribution
- research/3.5/scripts/R2a_test.py — Q1–Q3 pre-listed variants
- research/3.5/scripts/R2a_posthoc.py — post-hoc checks on V7 (depth control, Dilution interaction)
- Results JSON (scratchpad): /private/tmp/claude-501/s/807778857753/scratchpad/r2a_results.json, r2a_posthoc.json
