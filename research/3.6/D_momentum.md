# Team D ("T-momentum"): punished while the business is accelerating

Agent T-momentum, 2026-12-21. Protocol: research/3.6_tournament_protocol.md. Scoring: pipeline/harness.py.
Scripts: research/3.6/scripts/D_*.py. Derived data: cache/history/tournament/D_*. Every rule is logged to
cache/history/variants_log.jsonl with agent "T-momentum".

## Hypothesis
Fundamental momentum (accelerating revenue, expanding margins, positive earnings surprises) predicts returns and is
under-reacted to (Bernard & Thomas 1989; Chan, Jegadeesh & Lakonishok 1996; Novy-Marx 2015). The disconnect worth
buying is not "fell more than fundamentals fell" (R2a: failed, mostly depth of fall) but "fell while fundamentals are
improving".

## Features (point-in-time, written before any test)
For each company and each filing date, the SEC company facts as filed by that date (`sec.as_of`); each panel month uses
the latest filing on or before the month-end. Quarter k = the 3-month period ending about 91·k days before the latest
reported quarter end E (`sec.quarter_value`, tolerance 12 days; Q4 derived from annual minus 9-month YTD where needed).
Features are blank if E is more than 200 days before the month-end.
- yoy_k = revenue Q_k ÷ Q_{k+4} − 1. **acc1** = yoy_0 − yoy_1 (acceleration); **acc2** = yoy_0 − yoy_2; **n_acc** = consecutive
  quarters, from the latest, in which yoy rose.
- **dgm_q** = quarterly gross margin Q_0 − Q_4; **dom_q** = quarterly operating margin Q_0 − Q_4.
- **SUE** (seasonal random walk with drift, Bernard & Thomas): X_k = Q_k − Q_{k+4}; SUE = (X_0 − mean X_1..8) ÷ stdev X_1..8
  (at least 6 of the 8). Computed for operating income (**sue_oi**), net income (**sue_ni**), revenue (**sue_rev**). Also a
  no-drift version X_0 ÷ stdev X_1..8 (**sue0_***).
- **fresh_days** = month-end − filing date of the latest quarter's revenue figure.
- Punished: excess_decline ≤ −0.25 (D-038). Dilution: panel d_dil_1y.

## Pre-listed first 10 rules (fixed before running)
P = eligible & excess_decline ≤ −0.25. All event-study, `harness.assess(d, mask)`, 12-month outcome vs same-month,
same-size peers.
- D00 reference: P alone.
- D01: P & acc1 > 0.
- D02: P & sue_oi > 0.
- D03: P & sue_ni > 1.
- D04: P & dom_q > 0 & dgm_q > 0.
- D05: P & acc1 > 0 & dom_q > 0 & sue_oi > 0 (triple).
- D06: D05 & d_dil_1y ≤ 0.03.
- D07: D05 & size = large (≥ $10B).
- D08: P & yoy_0 > yoy_1 > yoy_2 & yoy_0 > 0 (two quarters of acceleration, growing).
- D09: P & composite in top third of the month's eligible names (composite = mean within-month percentile of acc1,
  sue_oi, dom_q; at least 2 present).
- D10: D05 & fresh_days ≤ 60.


Note: after the first 10, `sue_gp` (gross-profit SUE, same formula) was added to the features (used in D43, D45).

## Results (run 2026-12-21)

**Data.** Features built from cached SEC company facts only (no network), filings up to 2023-12-31, 462 companies
(all eligible dev+val companies, incl. delisted). Coverage: revenue YoY on 83% of eligible rows, operating-income SUE on
71% of punished rows. Check: yoy_0 matches the panel's independently computed i_q_yoy_latest exactly (corr 1.0).
Search used: **55 dev rules (D00–D54) + 6 val reads**, all logged with agent "T-momentum".

### 1. The pre-listed hypothesis (earnings/margin momentum) fails within punished names
Dev 2012–2021, event study vs same-month, same-size peers (excess, t yearly, years positive, precision):

| Rule | Events / names | Excess | t | Yrs+ | Precision | Lose30 |
|---|---|---|---|---|---|---|
| D00 P alone | 5,739 / 344 | −1.5 | −1.30 | 5/10 | 0.425 | 26.5% |
| D01 P & revenue accelerating | 1,778 / 248 | +1.9 | 0.86 | 4/10 | 0.460 | 24.2% |
| D02 P & operating-income SUE > 0 | 1,555 / 210 | −5.6 | −1.71 | 3/10 | 0.423 | 26.9% |
| D03 P & net-income SUE > 1 | 618 / 148 | +0.7 | 0.42 | 6/10 | 0.422 | 28.3% |
| D04 P & op. and gross margin expanding | 1,242 / 183 | −5.0 | −1.20 | 3/10 | 0.416 | 29.8% |
| D05 P & acc & margin & SUE (triple) | 607 / 142 | +0.9 | −0.12 | 6/10 | 0.466 | 28.0% |
| D06 D05 & dilution ≤ 3% | 296 / 78 | +7.7 | 2.63 | 8/10 | 0.588 | 16.2% |
| D07 D05 & large | 166 / 43 | +6.6 | 1.04 | 4/7 | 0.440 | 37.3% |
| D08 P & two quarters of acceleration | 728 / 169 | +1.3 | 0.26 | 6/10 | 0.477 | 25.4% |
| D09 P & momentum composite top third | 715 / 164 | +0.2 | 0.04 | 4/10 | 0.434 | 29.8% |
| D10 D05 & reported ≤ 60 days ago | 410 / 134 | +0.4 | −0.15 | 7/10 | 0.449 | 27.1% |

Quintile diagnostic within punished names (descriptive, D_diag.py): revenue measures lean the right way (Q5 − Q1:
acc2 +7.3, n_acc +7.2, revenue SUE +4.6 points), but **margin expansion and earnings surprises lean the wrong way**
(op-margin change −4.2, net-margin change −6.1, operating-income SUE −3.8). A punished company whose margins just jumped
did *not* do better: earnings momentum is not under-reacted to here. Low dilution (+6.3) is the strongest single input,
as in D-053/D-055. Freshness of the report did not matter.

### 2. The corner that looked promising on dev: punished, not diluting, revenue above its own trend
Unconditional fundamental momentum adds little (D17, all eligible names: +1.7, t 1.42). Revenue momentum alone in punished
names adds little (D32: +1.3). Dilution alone in punished names: +2.1 (D11). **Together** they produced a consistent dev
result across neighbours (dilution 1–5%, punishment −20/−30/−35%, SUE threshold 0/0.5): excess +3 to +13, precision
0.53–0.61, share losing > 30% vs SPY 13–19% (punished set 26.5%).

Promoted on dev (all pass `promotion_check`):

| Rule | Definition | Ev / names / per month | Excess | Median | Prec. | t | Yrs+ | Top name | Lose30 | 24m (t) |
|---|---|---|---|---|---|---|---|---|---|---|
| D22 | P & dil ≤ 3% & sue_rev > 0 & acc2 > 0 | 500 / 104 / 4.8 | +7.6 | +6.6 | 0.580 | 3.42 | 10/10 | 3.4% | 15.4% | +9.2 (1.61) |
| D31 | P & dil ≤ 3% & sue_rev > 0 & yoy_0 > 0 | 691 / 115 / 6.2 | +10.0 | +6.1 | 0.567 | 3.09 | 9/10 | 2.9% | 15.9% | +12.5 (2.94) |
| D42 | D31 & dgm_q ≥ −0.02 | 440 / 86 / 4.3 | +12.9 | +7.9 | 0.614 | 2.81 | 8/10 | 3.2% | 12.5% | +19.4 (2.74) |
| D48 | D31 & 3-month vol not in top fifth of punished | 605 / 112 / 5.4 | +9.9 | +6.9 | 0.585 | 3.21 | 10/10 | 2.3% | 13.9% | +13.3 (2.95) |
| D50 | D22 & same vol filter | 434 / 100 / 4.1 | +8.6 | +7.2 | 0.597 | 3.81 | 9/10 | 3.9% | 12.4% | +11.3 (1.93) |
| D53 | D31 & TTM operating income > 0 | 537 / 98 / 5.0 | +9.7 | +6.8 | 0.594 | 3.17 | 9/10 | 3.5% | 12.7% | +17.0 (3.11) |
(Also passed: D06, D15, D29, D33, D36, D47, D54 — near-duplicates of the above.)

Dev warning signs already visible before val (D_robust.py): D31's gain is back-loaded (2012–16 +5.4, t 1.75; 2017–21
+14.1) and comes from names that stay flagged — counting only the first month a name is flagged gives +3.1 (t 0.54);
delisted names alone +3.8 (t −0.06). D22 was the most even (first-flag +7.0, t 2.0; both halves positive). Dev large
caps were strongest (+16 for D22/D31, precision 0.61–0.63) but only ~40 names and t < 2.5 (D27, D40, D51).

### 3. Validation 2022–2023: every promoted rule failed
| Rule | Ev / names / per month | Excess | Median | Precision | Lose30 | 2022 / 2023 cohorts | 24m | Large-cap part |
|---|---|---|---|---|---|---|---|---|
| D22 | 195 / 62 / 8.1 | **−6.1** | −8.2 | 0.374 | 25.1% | +0.3 / −12.5 | −4.5 | +0.9 |
| D31 | 326 / 78 / 13.6 | **−3.4** | −5.8 | 0.433 | 25.5% | +4.2 / −11.1 | +5.4 | +0.9 |
| D42 | 235 / 59 / 9.8 | **−3.1** | −5.0 | 0.447 | 24.3% | +8.6 / −14.8 | +4.4 | +1.2 |
| D48* | 311 / 77 / 13.0 | **−3.6** | −5.0 | 0.437 | 24.4% | +4.3 / −11.5 | +5.5 | +0.7 |
| D50* | 180 / 61 / 7.5 | **−7.8** | −7.8 | 0.378 | 23.9% | −0.1 / −15.4 | −1.8 | +0.2 |
| D53* | 226 / 60 / 9.4 | **−5.7** | −3.9 | 0.447 | 25.2% | +4.2 / −15.7 | +3.5 | −8.1 |
\* written after the first three failed on val (val-informed); they fail anyway.
Reference on val: punished names −4.9 (precision 0.403); punished & dilution ≤ 3% −2.1 (0.427). So on val the momentum
conditions made the low-dilution punished set *worse*, not better. Confirmation rule (same sign, ≥ half the dev
excess) is not met by any rule. The left-tail improvement also disappeared (lose30 24–26% vs 13–16% on dev).

### What didn't work
- Earnings surprise (operating income, net income, EPS SUE), margin expansion (gross, operating, net), consecutive
  improvement counts, the three-part momentum composite, report freshness: no edge within punished names on dev; margin
  and earnings surprises lean negative.
- Gross-profit surprise weaker than revenue surprise (D43 +4.5, t 1.12).
- Ranking by revenue surprise (D46, top 5 a month): +8.9, t 2.30, not promoted.
- Volatility and profitability guards (D48–D54) did not rescue val.
- Large caps: best dev numbers but too few names for the bar; on val roughly zero (+0.2 to +1.2; D53 −8.1).

### Honest reading
The family produced a set of dev rules that look strong and robust to neighbouring thresholds (precision ~0.58–0.61,
t 2.6–3.8, 9–10 of 10 years, half the left-tail risk), but **none confirmed on 2022–2023**: all were negative at 12
months, driven by 2023 cohorts (−11 to −16 points). With 55 rules searched, a dev t of ~3 is roughly what the best of a
correlated search would produce by chance, and the back-loaded, persistence-driven dev profile of D31 fits that
reading. Two years of val is short and 2023 was an unusual regime, so the val failure is not proof of no effect either;
the 24-month val numbers for D31/D42/D48 are mildly positive (+4 to +5). Confidence that "punished while the business
accelerates" identifies outperformers: **low**. No rule from this team is recommended for the sealed test; if the red
team wants one, D22 (most even on dev, simplest acceleration definition) or D31 are the candidates, with the val failure
stated.

## Files
- research/3.6/scripts/D_features.py (features), D_common.py (loader/runner), D_run1–D_run7.py (rules),
  D_diag.py (quintile diagnostic), D_robust.py (dev robustness), D_val.py / D_val2.py / D_val3.py (val reads).
- cache/history/tournament/D_features.pkl (24,909 company-months).
