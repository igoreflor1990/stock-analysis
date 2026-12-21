# R3a — Round-1 tests T1, T3, T4 rerun with companies that stopped trading

Agent R3a, 2026-12-21. Protocol: research/3.5_validation_protocol.md (incl. the "Companies that stopped trading" section).
Scoring: pipeline/evaluate.py (now reads `panel_full.pkl`). Every result is logged to cache/history/variants_log.jsonl
with agent "R3a" (399 lines). Hold-out not read by any route: `evaluate.load` refuses it, daily prices are cut at
2023-12-31, insider trades at 2023-12-31.

## What was run
- **Same pre-listed variants as round 1** (T1_punished.md, T3_fundamentals.md, T4_flags.md): scripts copied to
  `research/3.5/scripts/R3a_*.py` and changed only where needed: prices from `delisted_panel.daily_prices()` (includes
  `.DL` symbols), output paths, logging agent. W4 (the dev-fitted weight set) was re-fitted on the new dev data, as its
  pre-listed rule says (now Cheap 38%, Dilution 62%; round 1 was Cheap 13%, Dilution 87%).
- Insider buying: `cache/insider_purchases.csv` only covers today's universe companies, so **companies that stopped
  trading have no insider data; the insider test is on survivors only** (as in round 1).
- Added as asked: (1) composition and outcome of delisted punished names; (2) exit-penalty robustness (0%, 30% default,
  100%), plus a survivors-only run on the same cleaned panel, which separates the effect of adding delisted companies
  from the other panel changes (market-cap cleaning). Two diagnostics, labelled as such: short-history flag data check,
  takeover-window check. No new signal variants.
- `R3a_common.py` patches `evaluate.load` at runtime only (penalty and sample switches); pipeline/ is unchanged.

**Data.** Dev: 21,538 eligible company-months (round 1: 16,640), of which 5,289 (25%) belong to 137 companies that
stopped trading; punished 5,739 (~48 a month; round 1 ~35). Val: 6,922 eligible (772 delisted, 63 companies); punished
3,011 (~126 a month; round 1 ~112). x = 12-month return minus SPY unless stated. t = yearly-block t (dev only; val has
two years, so no t). Tail = share losing > 30% vs SPY.

## 1. Who the punished delisted companies are, and how they did

| | Dev | Val |
|---|---|---|
| Punished eligible rows from delisted companies | 1,743 of 5,739 (30%), 108 companies | 359 of 3,011 (12%), 49 companies |
| Exit reasons (companies) | acquired 93, taken private 9, stopped filing (unexplained) 4, delisted (unexplained) 1, bankruptcy 1 | acquired 40, taken private 6, stopped filing (unexplained) 2, bankruptcy 1 |
| Rows whose 12-month window runs into the exit | 245 | 105 |

Outcome, punished delisted vs punished survivors (monthly averages; within the same months):

| | Dev mean | Dev median | Dev tail | Dev 24m mean gap | Val mean | Val median | Val tail | Val 24m mean gap |
|---|---|---|---|---|---|---|---|---|
| Delisted | −2.5% | −3.7% | 22.6% | | −11.3% | −7.6% | 29.5% | |
| Survivors | +5.2% | −6.3% | 28.1% | | −9.8% | −17.4% | 37.1% | |
| Gap | **−7.7 pts** | | | **−16.4 pts** | −1.5 pts | | | −7.4 pts |

By exit type (pooled):
- Acquired or taken private (102 companies dev, 46 val): mean −1.3% / −6.6%, median −3.5% / −7.1%, tail 22% / 29%.
  Windows that end in the deal earned +22% (dev) / +25% (val) vs SPY (deal premiums).
- Bankruptcy or unexplained (6 companies dev, 3 val; 63 / 13 rows): mean −15% / −15%, median −11% / −29%, tail 32% / 46%.

**Reading.** In this universe (≥ $1B market cap, tech) companies rarely go bust; nearly all exits are takeovers. The
survivor-only panel's bias came from the **right tail**: today's survivors include the big long-run winners, so
survivors' mean was higher while their median and tail were, if anything, worse. Adding the delisted names lowered the
punished group's dev mean from +4.3% to +2.3%.

## 2. Exit-penalty robustness (bankruptcy/unexplained exits: 0%, 30% default, 100%)

Headline statistics (punished names unless stated):

| Statistic | Dev 0% | Dev 30% | Dev 100% | Val 0% | Val 30% | Val 100% |
|---|---|---|---|---|---|---|
| Gate −25% vs rest (pts) | −3.55 | −3.58 | −3.65 | −10.6 | −10.6 | −10.7 |
| Punishment IC, all eligible | −0.067 | −0.067 | −0.068 | −0.148 | −0.148 | −0.148 |
| Intact IC | −0.041 | −0.040 | −0.037 | −0.001 | +0.001 | +0.004 |
| Cheap IC | +0.065 | +0.067 | +0.067 | −0.007 | −0.009 | −0.011 |
| Dilution IC | +0.107 | +0.107 | +0.107 | +0.078 | +0.077 | +0.076 |
| W3 equal-4 IC | +0.065 | +0.067 | +0.069 | +0.090 | +0.089 | +0.089 |
| Leverage flag 4a tail gap | −1.5 | −1.5 | −1.6 | +7.0 | +6.8 | +7.0 |
| Short-history 6a tail gap | +18.5 | +18.7 | +19.0 | +14.0 | +14.4 | +14.8 |

**The penalty does not matter** (no headline moves more than 0.004 in IC or 0.5 pts). Only 9 punished companies had a
bad exit, and only 35 of their eligible rows have a window that reaches the exit.

**Attribution: survivors only on the same (cleaned) panel → full panel**, dev: punishment IC −0.053 (t −1.34) → −0.067
(t −2.41); gate vs rest −2.3 (t −0.87) → −3.6 (t −1.95); Cheap −0.006 → +0.067; Intact −0.049 (t −2.06) → −0.040
(t −1.22); W3 +0.017 → +0.067; short-history tail gap t 1.42 → 5.16. Survivors-only reproduces round 1 roughly, so
the changes below come from adding the delisted companies.

## 3. T1 — Punished

| Item | Round 1 dev / val | Now dev / val |
|---|---|---|
| Gate −25% vs rest, x_12m | −3.3 (t −1.38) / −11.0 | **−3.6 (t −1.95)** / −10.6 (2022 −8.9, 2023 −12.4) |
| Gate mean / median / tail | +4.3% / −6.8% / 28.4% ; −9.9% / −17.5% / 37.1% | +2.3% / −5.2% / 26.5% ; −9.7% / −16.5% / 36.2% |
| x_6m, x_24m gap (dev) | −2.5 (t −1.48), −1.8 (t −0.44) | −2.6 (t −2.26), −1.9 (t −0.61) |
| Punishment IC, all eligible | −0.063 (t −1.65) / −0.154 | **−0.067 (t −2.41)** / −0.148 |
| IC within punished | −0.064 (t −1.26) / −0.069 | −0.066 (t −2.08) / −0.069 |
| Deciles D1 → D10 mean (dev) | 8.6% → 2.7% | 6.2% → −0.1% |
| Tail D1 → D10 | 9.7% → 30.7% / 17.8% → 42.0% | 10.1% → 29.8% / 18.1% → 41.9% |

Q2 measures (IC all eligible dev (t) / val; paired IC vs default dev (t) / val; top-30% gate vs default dev (t) / val; tail vs default dev / val):
- (b) raw from high: −0.068 (−2.18) / −0.139; −0.001 (−0.12) / +0.009; −0.1 (−0.11) / +1.4.
- (c) beta 1: −0.067 (−2.41) / −0.141; +0.000 / +0.007; −0.1 (−0.48) / +1.2.
- (d) 12m vs SPY: +0.004 / −0.102; +0.072 (1.86) / +0.046; +1.4 (0.91) / +1.4; tail −6.0 / −2.3.
- (e) 6m vs SPY: −0.014 / −0.073; +0.053 (1.98) / +0.075; +0.5 (0.51) / +2.9; tail −3.3 / −4.2.
- (f) vs industry: −0.063 (**−2.94**) / −0.166; +0.004 / −0.018; +0.2 / +0.1.
- (g) near 12m low: +0.016 / +0.031; +0.083 (1.71) / +0.179; +0.6 (0.26) / +6.6; tail −7.0 / −14.8.

Q3 thresholds (dev names/mo, mean, tail, paired vs −25% (t); val paired): −15%: 76, +3.5%, 22.2%, +1.1 (1.82); +2.4.
−20%: 61, +3.0%, 24.0%, +0.6 (1.65); +1.3. −30%: 37, +1.9%, 28.7%, −0.5 (−1.02); −1.0. −40%: 21, +1.5%, 32.1%,
−0.8 (−0.68); −1.9. Bottom 30%: 53, +2.2%, 24.3%, −0.1 (−0.17); −1.2. Monotonic in both periods, as before.

Q4 round-trips: 18% (dev) / 8% (val) of punished. vs other punished: −4.4 pts (t −0.78), median −18.8%, tail 41%;
24m −10.2 / val −11.7, tail 47%. Excluding them: +0.8 (t 0.83) dev, −0.2 val.

Q5 beta: back-out check corr 1.000. Gate raw vs Blume +0.2 (t 1.74) dev, −0.1 val; beta 1 vs Blume −0.3 (t −2.68)
dev, +1.1 val. Overlap 97% / 93%. Differences are fractions of a point.

Q6 extras (within punished): 6a time since high IC +0.052 (t 1.77) / +0.032 (round 1 +0.025 / +0.026).
**6b speed of decline IC −0.117 (t −2.79) / −0.079** (round 1 −0.085 (t −1.94) / −0.080); dev quintiles
+6.1, +3.8, +4.1, +0.7, **−2.7%**; val not monotonic (−7.3 … −12.2 … −8.5). 6c vol-scaled: not better than default
on dev (+0.7, t 0.52), tail −3.9 / −6.3.

## 4. T3 — Intact, Cheap, Quality, Dilution (punished names)

| Signal | Round 1 dev IC (t) / val | Now dev IC (t) / val | Now Q5−Q1 dev / val |
|---|---|---|---|
| Intact change composite (9) | −0.060 (−2.35) / −0.005 | −0.040 (−1.22) / +0.001 | −4.3 / +3.2 |
| Billings gap | **−0.170 (−4.86)** / +0.037 | −0.044 (−1.34) / +0.001 | −6.0 / +0.2 |
| Fresh break (q_break) | +0.069 (1.51) / −0.001 | +0.059 (2.13) / −0.007 | +8.8 / −1.6 |
| Level composite | −0.013 / −0.023 | −0.019 (−0.37) / −0.034 | |
| Change − level | −0.040 (−0.90) / +0.016 | −0.015 (−0.34) / +0.042 | |
| Acquisition rule effect | +0.002 / −0.002 | −0.008 (−1.22) / −0.006 | |
| Acquisition-distorted vs other punished | −3.3 / −8.9 pts | **−6.3 / −8.4 pts** (tail 29% / 40%) | |
| Cheap composite B | +0.016 (0.38) / −0.023 | **+0.067 (1.33)** / −0.009 | +0.6 / −5.3 |
| Cheap U / R | +0.019 / +0.013 ; −0.026 / −0.023 | +0.069 / +0.061 ; −0.011 / −0.007 | |
| R − U, B − U | −0.017 (−0.72), −0.003 ; +0.001, +0.003 | −0.012 (−0.64), −0.002 ; +0.003, +0.003 | |
| EV/GP fallback, loss-makers | −0.094 (−1.76) / −0.080 | +0.047 (0.07) / −0.023 | |
| Cheap B, USD filers only | +0.023 / −0.081 | +0.068 (1.46) / −0.065 | |
| Quality: GP/op. assets | −0.038 / +0.041 | −0.006 / +0.077 | |
| op − total assets | +0.020 (1.06) / +0.023 | +0.021 (0.87) / +0.027 | |
| Quality 0.75/0.25 with steadiness | −0.018 / +0.046 | −0.002 (0.00) / +0.078 | −0.6 / +8.8 |
| steadiness added | +0.017 (1.72) / +0.003 | +0.002 (0.19) / 0.000 | |
| Dilution 3y (default) | +0.105 (1.75) / +0.090 | **+0.107 (2.11)** / +0.077 | +6.6 / +5.2 |
| Dilution 1y / latest q | +0.059 / +0.133 ; +0.065 / +0.038 | +0.095 / +0.119 ; +0.095 / +0.049 | |
| Dilution 3y, 24 months | +0.143 (2.54) / +0.046 | +0.136 (2.55) / +0.035 | |
| Punished depth (component) | −0.067 / −0.069 ; 24m −0.130 (−3.82) | −0.066 (−2.16) / −0.068 ; 24m −0.111 (−3.65) | |

Falling knives, top fifth vs all punished (dev / val): Dilution 14.1% vs 24.8% / 23.5% vs 35.3% (round 1: 16% vs 28% /
24% vs 36%); Cheap 19.7% vs 26.2% / 36.2% vs 36.3%; Quality 27.9% / 33.1%; Intact 33.2% / 35.4%.
Pooled quintiles, cheapest vs dearest (dev): median −1.9% vs −11.0%, tail 19.6% vs 36.1%, winners > +50% 10.8% vs 12.9%.

Overlap (average monthly rank correlation, dev / val): Cheap~Dilution 0.42 / 0.44; Punished~Dilution −0.14 / −0.32;
Punished~Intact −0.13 / −0.08; Intact~Quality 0.11 / 0.03; others |r| < 0.09.

Combined weight sets (punished; IC dev (t) / val; top-fifth tail dev / val; all punished 26% / 36%):

| Weights | Round 1 | Now | Now 24m dev | Now tail |
|---|---|---|---|---|
| W1 equal 5 | +0.028 (0.64) / +0.058 | +0.051 (1.38) / +0.065 | +0.057 | 22.2% / 30.7% |
| W2 illustrative | +0.016 (0.38) / +0.029 | +0.048 (1.27) / +0.042 | +0.055 | 20.8% / 34.6% |
| **W3 equal 4, no Punished** | +0.032 (0.66) / +0.077 | **+0.067 (1.54) / +0.089** | +0.103 (t 2.12) | 18.7% / 31.1% |
| W4 dev-fitted | +0.082 (1.38) / +0.070 (87% Dil.) | +0.095 (1.77) / +0.049 (62% Dil., 38% Cheap) | +0.131 | 16.0% / 27.1% |
| W5 Cheap + Quality | +0.019 (0.48) / +0.024 | +0.060 (1.26) / +0.054 | +0.076 | 18.4% / 35.9% |

Missing data: M2 − M1 +0.007 (t 0.78) / −0.002; complete cases (78% / 81% of rows) +0.049 / +0.004; Intact neutral
fill − drop −0.009 / −0.009. Incomplete rows earned +1.2% vs −0.5% (dev), −10.2% vs −9.1% (val).

Diagnostic (takeover check): dropping the 236 dev / 94 val rows whose window ends in an acquisition leaves Cheap at +0.068
(t 1.36) dev and W3 at +0.071; the Cheap gain does not come from deal premiums. It comes from the pre-exit history of
companies that later stopped trading (expensive ones among them did badly).

## 5. T4 — Value-trap flags (punished names; within-month flagged minus unflagged; tail gap + = flag catches more losers)

| Flag | Dev share | Dev tail gap (t) | Dev median gap | Dev mean gap (t, yrs worse) | Val share | Val tail | Val median | Val mean | Round 1 tail dev / val |
|---|---|---|---|---|---|---|---|---|---|
| 1d capex rule | 16.9% | −3.2 (−0.80) | +4.7 | +4.4 (0.88, 3/10) | 16.6% | −0.8 | +7.8 | +9.6 | −6.5 (−2.1) / −3.7 |
| 1e capex "2 reds" | 4.3% | +2.5 | +3.8 | +0.5 | 2.9% | −14.0 | +17.1 | +13.9 | +10.2 / −10.8 |
| 2a falling rev & margin | 12.5% | −5.4 (−1.45) | +4.0 | +5.5 | 7.9% | −2.2 | +9.3 | +5.4 | −1.9 / −1.8 |
| 3a burn + dilution > 5% | 13.3% | +7.4 (1.18) | −1.0 | −3.9 (−0.41, 6/10) | 23.9% | +3.1 | +1.0 | +5.8 | +8.6 / +3.7 |
| 3b burn + dilution > 10% | 5.6% | +9.4 (1.46) | +4.4 | −0.5 | 10.1% | +3.0 | +4.1 | +6.7 | +14.4 / +1.2 |
| 4a leverage 3× | 15.1% | −1.5 (−0.44) | +3.2 | +3.9 | 23.0% | +6.8 | −2.7 | −0.3 | −1.4 / +9.5 |
| 4b leverage 5× | 9.3% | +2.4 (0.48) | +10.1 | +11.1 | 17.2% | +5.5 | +0.3 | +2.5 | +3.7 / +9.0 |
| 5a receivables top decile | 7.3% | +4.8 (0.79) | +0.5 | −0.1 | 8.9% | +12.2 | −7.5 | −8.0 | +2.3 / +13.0 |
| 5b incl. acq-blanked | 10.2% | +6.5 (1.46) | +1.9 | −1.2 | 11.0% | +13.5 | −10.7 | −9.0 | +4.6 / +11.8 |
| **6a short history** | 21.7% | **+18.7 (5.16)** | −8.6 (−1.61) | −8.0 (−1.59, 7/10) | 30.2% | **+14.4** | −15.2 | −9.0 (2/2) | +17.9 (1.5) / +12.7 |
| 6b too new only | 9.9% | +13.3 (3.27) | +2.4 | +2.0 | 14.4% | +4.7 | −2.9 | −4.9 | +3.3 / +2.7 |
| 7a impairment > 5% | 2.2% | +4.0 | +9.2 | +6.6 | 2.2% | +13.9 | +2.5 | +0.9 | +13.9 / +13.5 |
| 9a runway < 1.5y | 1.6% | +8.2 (0.68) | −9.0 | −12.6 (−1.37) | 2.4% | +6.9 | +8.1 | +6.1 | +7.1 / +1.0 |
| 10 accruals top decile | 9.8% | +0.9 (0.34) | +1.8 | −0.8 (0.0, 8/10) | 7.4% | +5.8 | −7.1 | −10.3 | +4.2 / +4.2 |
| 11 fresh revenue break | 16.8% | −0.2 | −2.0 | −0.4 | 23.9% | −0.2 | +1.3 | +3.9 | −2.5 / +1.1 |

(1a–1c, 2b, 4c, 5c, 7b, 7c, 9b are in the variants log and r3a_t4_results_full_pen30.json; none changes the picture.)
Short history hits 25% (dev) / 26% (val) of the top-decile winners vs 22% / 30% of rows: on dev it still removes
slightly more than its share of winners (recent listings are higher-variance), but it now catches far more losers and
its median and mean are worse in both periods. Diagnostic: 270 of 2,153 short-history punished rows (13%)
belong to companies with more than 4 years of trading (re-domiciles with a new CIK, e.g. ARRS 2016; SEC data start,
e.g. CY 2012). Dropping them leaves the result unchanged (dev tail gap +17.6, t 4.83; val +14.2).

**Insider buying (survivors only; 2020-07..2023)** — dev 1,330 rows / 18 months, val 2,652 / 24 months:
≥ 1 buyer: mean gap +8.9 / +21.3 pts (round 1 +10.1 / +21.5), median +10.0 / +25.9, tail −23.4 / −20.0;
≥ 2 buyers: +24.7 / +24.9, tail −26.5 / −20.6. Not testable on delisted companies.

## 6. Round-1 conclusions: still holds, changed or reversed?

| Round-1 conclusion | Now (dev / val) | Status |
|---|---|---|
| T1 Punished names don't beat the rest | −3.6 pts (t −1.95) / −10.6 | **Holds, stronger** |
| T1 Deeper fall = worse (negative dose-response) | IC −0.067 (t −2.41) / −0.148; tail 10% → 30% | **Holds, stronger** (now past the t ≈ 2 bar) |
| T1 Keep excess decline + Blume; no measure better by t ≥ 2 | best paired IC (e) +0.053 (t 1.98); gate diffs ≤ +1.4 (t < 1) | Holds |
| T1 (d)(e)(g) "less bad", cut falling knives | (g) tail −7.0 / −14.8; (d) −6.0 / −2.3 | Holds |
| T1 Industry-relative fall is worst | IC −0.063 (t −2.94) / −0.166 | Holds |
| T1 Keep −25%; deeper gates worse, looser not significant | −15%: +1.1 (t 1.82) / +2.4; −40%: −0.8 / −1.9 | Holds (looser gate closer to the bar) |
| T1 Round-trips worse, keep as label | −4.4 (t −0.78) / −11.7; excluding +0.8 / −0.2 | Holds |
| T1 Beta method doesn't matter | ≤ 0.3 pts either way | Holds |
| T1 Speed of decline: candidate, just under bar | IC −0.117 (**t −2.79**) / −0.079 | **Changed (stronger): passes the bar on dev, same sign val** |
| T3 Intact has no positive effect (dev negative, val ~0) | −0.040 (t −1.22) / +0.001 | Holds; the negative sign weakened (part survivorship) |
| T3 Billings gap strongly negative on dev | −0.044 (t −1.34) / +0.001 | **Changed: mostly a survivor effect** |
| T3 Acquisition rule harmless; distorted names worse | rule −0.008; distorted −6.3 / −8.4 pts | Holds (distorted effect stronger on dev) |
| T3 Cheap ~0; fallback negative for loss-makers | Cheap B +0.067 (t 1.33) / −0.009; fallback +0.047 / −0.023 | **Changed: Cheap positive on dev, not confirmed on val; fallback no longer negative** |
| T3 Industry-relative ranking adds nothing (U ≈ R ≈ B) | R − U −0.012 / +0.003 | Holds |
| T3 Quality ~0 dev, mildly + val; op-assets beats total assets | −0.002 / +0.078; op − total +0.021 / +0.027 | Holds |
| T3 Steadiness part helps slightly | +0.002 (t 0.19) / 0.000 | Changed: no effect (harmless) |
| T3 Dilution is the most consistent signal | +0.107 (**t 2.11**) / +0.077; 24m t 2.55; knife 14% vs 25% / 24% vs 35% | **Holds, stronger** |
| T3 Equal weights (W3) beat the fitted tilt on val | W3 +0.067 (t 1.54) / +0.089 vs W4 +0.095 / +0.049 | **Holds** |
| T3 Punished depth works backwards; weight 0 | −0.066 (t −2.16) / −0.068; 24m t −3.65 | Holds |
| T3 Cheap~Dilution overlap 0.4 | 0.42 / 0.44 | Holds |
| T3 Drop-and-renormalise for missing data | M2 − M1 +0.007 / −0.002 | Holds |
| T4 No flag meets the exclusion bar | true for all except short history | Holds, with one exception |
| T4 Capex rule points the wrong way | 1d tail −3.2 (t −0.80) / −0.8 (was t −2.1) | Holds in direction, weaker; label only |
| T4 Broken fundamentals / fresh break add nothing | 2a −5.4 / −2.2; 11 −0.2 / −0.2 | Holds |
| T4 Extreme accruals: leading candidate for a cap | mean −0.8 / −10.3; tail +0.9 / +5.8 | **Changed: dev effect gone; val only** |
| T4 Short history: label, higher variance not worse | tail +18.7 (**t 5.16**) / +14.4; median −8.6 / −15.2; mean −8.0 / −9.0 | **Changed: now clearly worse in both periods** |
| T4 Leverage: nothing on dev, worse on val | −1.5 / +6.8 | Holds (delisting fix barely tests it: 9 bad exits) |
| T4 Receivables: val-only | tail +4.8 / +12.2, mean −0.1 / −8.0 | Holds |
| T4 Impairment, runway: tiny samples | 24 / 16 companies | Holds |
| T4 Insider buying supports the bonus | +8.9 / +21.3, tail −23 / −20 (survivors) | Holds (untestable on delisted names) |

No round-1 conclusion **reversed**.

## Recommendations (for the main session; decisions are not made here)
1. Keep Punished as a gate with zero weight, −25%, excess decline with Blume beta. Evidence for "deeper = worse" is now
   past the protocol bar (dev t −2.41, val −0.148).
2. Keep Dilution as the strongest component (now t 2.11 dev, 2.55 at 24 months). The D-054 Dilution tilt is consistent
   with this rerun; equal weights stay the robust baseline (W3 beat the dev-fitted W4 on val again).
3. Cheap: don't raise its weight on this evidence (dev +0.067, t 1.33, val −0.009), but the round-1 worry that Cheap was
   useless or harmful is gone, and it still cuts falling knives on dev (cheapest fifth 20% vs dearest 36%). Keep the
   EV/GP fallback (its negative sign was a survivor effect).
4. **Short history (listed < 4 years or < 4 quarters of data) is the one flag that now passes the bar**: worse tail,
   median and mean in both periods. Candidate to move from label to an exclusion or cap in Discover. Test it as a
   portfolio rule in the round-3 portfolio test before adopting, because it likely overlaps with the "most volatile
   fifth" exclusion already adopted (D-054; recent listings are volatile).
5. Speed of decline (fast crash) now passes the t ≈ 2 bar on dev with the same sign on val. Candidate for the round-3
   flag/filter test together with volatility (likely overlapping).
6. Extreme accruals: downgrade from "leading cap candidate" to label (dev effect gone).
7. Leverage, runway and burn flags: still label only. The delisting fix adds only 9 bad exits among punished names, so
   it cannot test distress flags. State this rather than treat it as evidence that leverage is harmless.
8. Billings gap inside Intact: no reason to flip or drop it now (round 1's −4.86 was mostly survivorship).

## Caveats
- Survivorship reduced, not removed: 55 reused tickers (e.g. EMC, Dell, SanDisk), 104 names Tiingo lacks (mostly
  2012–2013 exits) and partial histories after ticker changes are still missing. 2012–2015 is the weakest.
- Bad exits are very rare (9 punished companies), so the −30% penalty and its 0% / 100% alternatives change nothing.
  Distress results rest on very few cases.
- Short-history flag: about 13% of flagged rows are data artifacts (new CIK after a re-domicile, SEC data start). The
  result survives removing them, but the flag's definition should use listing age from prices or filings, not the
  dilution-data source, before it becomes a rule.
- Delisted companies' industries come from SIC mapping; their currency is USD or CNY (FX as in round 1).
- Val has two years (no t); dev rests on 10 yearly blocks with overlapping monthly windows. 399 R3a log lines on top
  of earlier rounds: isolated |t| ≈ 2 results are expected by chance. Only results consistent across both periods
  carry weight.
- Insider data: survivors only, 2020-07..2023.
- Outcome windows for val signal months run into 2024–2025 by construction (evaluate.load); no 2024+ signal month read.

## Files
- research/3.5/scripts/R3a_common.py: runtime switches (exit penalty, survivors-only), patches `evaluate.load`.
- R3a_T1_derive.py, R3a_T1_punished.py: T1 rerun (prices via `daily_prices()`).
- R3a_T3_common.py, R3a_T3_parts.py, R3a_T3_combine.py, R3a_T3_tails.py: T3 rerun.
- R3a_T4_flags.py, R3a_T4_table.py: T4 rerun (insider on survivors only).
- R3a_robust.py: delisted composition, penalty 0/30/100%, survivors-only attribution.
- Raw outputs (scratchpad, reproducible by rerunning the scripts): r3a_t1_results_full_pen30.json,
  r3a_t3_parts_full_pen30.json, r3a_t3_combine_full_pen30.json, r3a_t4_results_full_pen30.json, r3a_robust.json in
  /private/tmp/claude-501/s/807778857753/scratchpad/.
- Run: `cd stock-analysis && PYTHONPATH=.:research/3.5/scripts .venv/bin/python research/3.5/scripts/R3a_<name>.py`
  (order: T1_derive → T1_punished; T3_parts → T3_combine → T3_tails; T4_flags; then R3a_robust, which reads the W4
  weights from scratchpad/r3a_w4.json = max(0, dev component IC) taken from r3a_t3_combine_full_pen30.json).
