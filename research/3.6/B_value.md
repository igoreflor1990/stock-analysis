# Team B ("T-value") — cheap against its own history and against what it is delivering

Agent T-value, 2026-12-21. Protocol: research/3.6_tournament_protocol.md. Scoring: pipeline/harness.py (every rule
logged with agent "T-value"). Scripts: research/3.6/scripts/B_*.py. Derived data: cache/history/tournament/B_*.

## Pre-listed first 10 rules (written before any outcome was looked at)

Definitions used below (all point-in-time: SEC TTM inputs as filed by the month-end, market cap at the month-end,
reporting currency converted to USD with month-end FX as in T3_common):
- EV = market cap + debt − cash. Multiples: EV/sales, EV/GP, EBIT/EV, (FCF−SBC)/EV, after-tax EBIT yield
  (0.79·EBIT/mcap).
- **Own-history discount** of a multiple = log(multiple now) − median log(multiple) over the company's own panel
  months t−36..t−1 (needs ≥ 24 of them); for yields: yield now − own median yield. Panel starts 2012-01, so
  own-history signals exist from ~2014.
- **Implied GP growth** (reverse DCF): the growth rate g that makes EV = PV of cash flow = 0.30·GP growing at g for
  5 years, fading linearly to 3% by year 10, terminal value at 3%, discount 9%. **Delivered growth**: TTM GP growth
  (1y, as filed) and GP CAGR vs the as-filed TTM 36 months earlier (3y). **Growth gap** = delivered − implied.
- **Intact guard (G)**: TTM revenue growth ≥ 5%, gross-margin change (i_d_gm) ≥ −2 pts, dilution d_dil_3y_pa ≤ 3%/yr.

| # | Rule | Universe |
|---|---|---|
| B01 | EV/GP own-history discount ≤ −0.40 (≥ 33% below own 3y median) | all eligible |
| B02 | B01 | large caps (≥ $10B) |
| B03 | B01 + G | all eligible |
| B04 | B01 + G | large caps |
| B05 | Composite own-history discount (mean of monthly percentile ranks of the 5 discounts) in top 10% + G | all eligible |
| B06 | 1y growth gap ≥ +15 pts + G | all eligible |
| B07 | B06 | large caps |
| B08 | 3y growth gap ≥ +15 pts + G | all eligible |
| B09 | EV/GP own-history discount ≤ −0.30 AND growth-adjusted EV/GP (T3 cheap_evgp) in the cheapest third that month + G | all eligible |
| B10 | (FCF−SBC)/EV ≥ own 3y median + 3 pts AND (FCF−SBC)/EV ≥ 4% + G | all eligible |

## Data built
- `research/3.6/scripts/B_build.py` → `cache/history/tournament/B_features.pkl` (70,701 company-months 2012-01..2023-12;
  later months dropped on load). Own-history medians use only the company's earlier panel months, so they exist from
  2014 (24 of 36 prior months needed); dev results therefore cover 2014–2021 (8 years), not 10.
- Reverse DCF (fixed: 30% of gross profit as long-run cash flow, 9% discount, 5 years at g then fade to 3%) is a
  monotone transform of EV/GP: median EV/GP 5.3× implies ~3.6% growth.
- Added during the search (all point-in-time): market cap/GP (cash-robust version of EV/GP), net cash share of market
  cap, own 3-year median of revenue growth and gross margin, a 12-month-minimum own-history variant, the monthly
  cross-sectional slope of log EV/GP on revenue growth (for a growth-adjusted own-history discount), entry events
  (12-month cooldown).
- `B_lib.py` (load/guard/run/entries), rounds `B_round1.py` … `B_round9.py`. Every rule logged to
  cache/history/variants_log.jsonl (agent "T-value", 56 lines) and with 24-month results to
  cache/history/tournament/B_results.jsonl.

## All 56 rules (dev 2012–2021; vs same-month, same-size benchmark; x = return minus SPY)

| Rule | Excess 12m | Median | Precision | t (yearly) | Years + | Names | Events/month | Lose>30% (bench) | Top name share | Excess 24m |
|---|---|---|---|---|---|---|---|---|---|---|
| **B01** EV/GP own-3y discount <= -0.40 | -1.5 | -2.9 | 0.47 | -0.38 | 4/8 | 106 | 8.7 | 0.19 (0.17) | MOMO 0.06 | +2.0 |
| **B02** EV/GP own-3y discount <= -0.40, large | +6.4 | +5.0 | 0.57 | 2.35 | 7/8 | 37 | 3.3 | 0.09 (0.17) | BIDU 0.12 | +11.3 |
| **B03** EV/GP own-3y discount <= -0.40 + guard | +5.5 | +8.2 | 0.54 | 1.55 | 7/8 | 37 | 2.2 | 0.09 (0.17) | CVLT 0.09 | +13.5 |
| **B04** EV/GP own-3y discount <= -0.40 + guard, large | +5.6 | +8.6 | 0.57 | 0.29 | 4/6 | 13 | 1.7 | 0.09 (0.17) | MU 0.19 | +14.3 |
| **B05** composite own-3y discount top 10% + guard | +1.4 | -1.0 | 0.50 | 0.39 | 4/8 | 67 | 4.3 | 0.14 (0.17) | MU 0.08 | +4.7 |
| **B06** 1y growth gap >= +15pts + guard | +0.6 | -3.8 | 0.45 | 0.27 | 6/10 | 126 | 11.9 | 0.19 (0.17) | AMZN 0.07 | +4.7 |
| **B07** 1y growth gap >= +15pts + guard, large | +2.0 | -3.2 | 0.46 | 0.77 | 5/10 | 49 | 5.4 | 0.22 (0.17) | AMZN 0.16 | +21.8 |
| **B08** 3y growth gap >= +15pts + guard | +5.6 | +2.1 | 0.53 | 1.27 | 5/7 | 47 | 6.1 | 0.16 (0.17) | AMZN 0.16 | +8.1 |
| **B09** EV/GP own-3y discount <= -0.30 & cheap_evgp top third + guard | +7.0 | +5.9 | 0.54 | 1.45 | 6/8 | 44 | 2.4 | 0.11 (0.17) | MU 0.11 | +17.7 |
| **B10** (FCF-SBC)/EV >= own 3y median +3pts & >= 4% + guard | -2.8 | -2.1 | 0.47 | -0.61 | 3/8 | 35 | 2.2 | 0.14 (0.17) | MU 0.16 | -19.3 |
| **B11** EV/sales own-3y discount <= -0.40, large | +4.0 | +0.6 | 0.50 | 1.66 | 7/8 | 40 | 3.6 | 0.08 (0.17) | BIDU 0.14 | +4.2 |
| **B12** EV/GP own-3y discount <= -0.30, large | +5.2 | +2.3 | 0.53 | 1.73 | 6/8 | 50 | 4.7 | 0.10 (0.17) | BIDU 0.10 | +10.6 |
| **B13** EV/GP own-3y discount <= -0.50, large | +8.9 | +6.3 | 0.58 | 2.37 | 6/7 | 24 | 2.4 | 0.11 (0.17) | BIDU 0.14 | +11.8 |
| **B14** EV/GP own-3y discount minus month median <= -0.40, large | +6.4 | +3.0 | 0.54 | 1.91 | 6/8 | 52 | 4.5 | 0.12 (0.17) | BIDU 0.10 | +11.0 |
| **B15** EV/GP own-3y discount <= -0.40 + light guard (rev g>=0, dGM>=-3pts), large | +2.2 | +2.4 | 0.52 | 0.43 | 4/7 | 31 | 2.6 | 0.09 (0.17) | BIDU 0.14 | +4.4 |
| **B16** EV/GP own-5y discount <= -0.40, large | +0.0 | -1.1 | 0.48 | 0.22 | 3/7 | 26 | 3.5 | 0.12 (0.17) | BIDU 0.19 | +0.6 |
| **B17** composite own-3y discount top 20% (all-universe rank), large | -2.4 | -3.4 | 0.45 | -1.69 | 3/8 | 92 | 13.9 | 0.12 (0.17) | BIDU 0.04 | -0.8 |
| **B18** EV/GP own-3y discount <= -0.40, mid | -8.6 | -15.7 | 0.36 | -1.01 | 3/8 | 49 | 4.4 | 0.27 (0.17) | MOMO 0.11 | -7.6 |
| **B19** EV/GP own-3y discount <= -0.40 & cheap_evgp top half, large | +8.4 | +5.2 | 0.60 | 1.65 | 6/7 | 29 | 2.9 | 0.09 (0.17) | MU 0.12 | +17.0 |
| **B20** large, top 3 per month by EV/GP own-3y discount (needs <= -0.20) | +3.8 | +2.5 | 0.52 | 1.3 | 6/8 | 31 | 2.8 | 0.11 (0.17) | BIDU 0.13 | +13.4 |
| **B21** punished (excess decline <= -25%), large [baseline] | +4.1 | -4.0 | 0.46 | 1.51 | 8/10 | 138 | 12.8 | 0.25 (0.17) | TWTR.DL 0.04 | +10.1 |
| **B22** punished & EV/GP own-3y discount <= -0.40, large | +9.4 | +6.7 | 0.58 | 2.23 | 6/8 | 28 | 2.7 | 0.11 (0.17) | BIDU 0.14 | +21.4 |
| **B23** NOT punished & EV/GP own-3y discount <= -0.40, large | +8.7 | +1.7 | 0.54 | 0.95 | 4/7 | 20 | 1.5 | 0.06 (0.17) | NTES 0.12 | +3.4 |
| **B24** EV/GP own-3y discount <= -0.40 & GP growth 1y >= 10%, large | +1.8 | +1.6 | 0.51 | 0.95 | 5/8 | 29 | 2.6 | 0.11 (0.17) | NTES 0.12 | +4.4 |
| **B25** EV/GP own-3y discount <= -0.40 & dilution 3y <= 3%/yr, large | +6.4 | +5.2 | 0.58 | 2.54 | 5/6 | 21 | 2.3 | 0.08 (0.17) | BIDU 0.21 | +15.6 |
| **B26** EV/GP own-3y discount <= -0.40 & revenue growth >= 5%, large | +5.7 | +4.2 | 0.55 | 1.75 | 6/8 | 29 | 2.7 | 0.08 (0.17) | BIDU 0.15 | +4.7 |
| **B27** EV/GP own-3y discount <= -0.40 & GM change >= -2pts, large | +4.2 | +4.2 | 0.55 | 0.9 | 4/7 | 33 | 2.5 | 0.11 (0.17) | JD 0.10 | +16.1 |
| **B28** EV/GP and EV/sales own-3y discounts both <= -0.40, large | +6.3 | +4.2 | 0.55 | 2.11 | 6/8 | 31 | 2.8 | 0.09 (0.17) | BIDU 0.15 | +10.1 |
| **B29** 3y growth gap >= +15pts, large | +1.7 | -3.8 | 0.45 | 0.43 | 4/7 | 43 | 9.1 | 0.16 (0.17) | AMZN 0.11 | +7.3 |
| **B30** EV/GP own-3y discount <= -0.40 & (FCF-SBC)/EV > 0, large | +0.3 | +1.1 | 0.51 | 0.3 | 4/7 | 28 | 2.9 | 0.10 (0.17) | BIDU 0.15 | +1.6 |
| **B31** EV/GP own-3y disc <= -0.40 & rev growth >= own 3y median -5pts, large | +2.2 | +3.3 | 0.52 | 1.17 | 5/8 | 26 | 2.0 | 0.13 (0.17) | NTES 0.17 | -6.5 |
| **B32** EV/GP own-3y disc <= -0.30 & rev growth >= own med -5pts & GM >= own med -2pts, large | +2.4 | +1.1 | 0.53 | 1.2 | 5/8 | 36 | 2.2 | 0.15 (0.17) | MU 0.11 | -0.3 |
| **B33** EV/GP own-3y disc <= -0.40 & rev growth >= own med -5pts & GM >= own med -2pts, all sizes | -1.2 | -4.4 | 0.46 | -0.18 | 3/8 | 58 | 3.0 | 0.22 (0.17) | SINA.DL 0.13 | -1.4 |
| **B34** punished & EV/GP own-3y disc <= -0.30 & rev growth >= own med -5pts, large | +1.9 | +1.1 | 0.52 | 1.03 | 5/8 | 32 | 2.3 | 0.14 (0.17) | BIDU 0.12 | +3.0 |
| **B35** EV/GP own-3y disc <= -0.30 & dilution 3y <= 3%/yr, large | +5.6 | +5.0 | 0.57 | 0.68 | 6/8 | 30 | 3.1 | 0.08 (0.17) | BIDU 0.17 | +10.6 |
| **B36** growth-adjusted own-3y EV/GP disc <= -0.40, large | -3.8 | -3.2 | 0.47 | -0.61 | 3/8 | 47 | 4.0 | 0.19 (0.17) | MU 0.12 | -10.2 |
| **B37** growth-adjusted own-3y EV/GP disc <= -0.40, all sizes | -1.2 | -4.9 | 0.45 | -0.31 | 4/8 | 120 | 9.5 | 0.21 (0.17) | MU 0.05 | -1.7 |
| **B38** growth-adjusted own-3y EV/GP disc <= -0.30, large | -3.9 | -2.6 | 0.47 | -0.88 | 2/8 | 65 | 5.5 | 0.17 (0.17) | MU 0.09 | -8.6 |
| **B39** market cap/GP own-3y discount <= -0.40, large | +5.8 | +5.2 | 0.56 | 2.53 | 6/8 | 36 | 3.3 | 0.09 (0.17) | BIDU 0.11 | +10.8 |
| **B40** EV/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large | +7.0 | +5.2 | 0.58 | 2.42 | 7/8 | 36 | 3.1 | 0.09 (0.17) | NTES 0.11 | +13.8 |
| **B41** punished large, top 5 per month by EV/GP own-3y discount (needs <= -0.20) | +6.8 | +3.8 | 0.53 | 1.53 | 6/8 | 43 | 3.0 | 0.10 (0.17) | MU 0.10 | +16.9 |
| **B42** EV/GP own-3y disc <= -0.40 & EV/GP below industry median, large | +8.2 | +7.1 | 0.64 | 2.45 | 4/6 | 26 | 2.4 | 0.08 (0.17) | BIDU 0.19 | +19.9 |
| **B43** after-tax EBIT/mcap >= own 3y median +3pts & > 0, large | -1.2 | +7.1 | 0.59 | 0.01 | 5/8 | 28 | 2.6 | 0.16 (0.17) | MU 0.22 | +17.2 |
| **B44** EBIT/EV >= own 3y median +3pts & > 0, large | -3.9 | +3.4 | 0.53 | -0.72 | 3/8 | 36 | 3.7 | 0.15 (0.17) | MU 0.14 | +7.8 |
| **B45** ENTRY (12m cooldown): market cap/GP own-3y discount <= -0.40, large | +3.3 | +3.0 | 0.53 | 1.83 | 5/8 | 36 | 1.8 | 0.12 (0.17) | BIDU 0.07 | +6.3 |
| **B46** ENTRY (12m cooldown): EV/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large | +2.8 | +1.4 | 0.52 | 0.75 | 5/8 | 36 | 1.7 | 0.13 (0.17) | BIDU 0.07 | +2.5 |
| **B47** market cap/GP own-3y disc <= -0.40 & net cash < 30% of mcap, large | +5.6 | +5.3 | 0.56 | 2.31 | 6/8 | 35 | 3.2 | 0.09 (0.17) | NTES 0.11 | +12.4 |
| **B48** market cap/GP own-3y disc <= -0.40 & dilution 3y <= 5%/yr, large | +8.5 | +6.0 | 0.60 | 0.86 | 5/7 | 22 | 2.4 | 0.07 (0.17) | BIDU 0.18 | +18.3 |
| **B49** market cap/GP own-3y disc <= -0.40, mcap $5-10B | +8.1 | +0.8 | 0.50 | 0.93 | 5/8 | 28 | 1.9 | 0.21 (0.17) | MOMO 0.15 | -5.8 |
| **B50** market cap/GP own-3y disc <= -0.40 & GP/op assets >= month median, large | -0.8 | -1.1 | 0.48 | 0.93 | 5/8 | 22 | 2.4 | 0.12 (0.17) | BIDU 0.21 | -5.8 |
| **B51** market cap/GP own-3y disc <= -0.40 (own history >= 12 months), large | +9.0 | +4.1 | 0.54 | 2.04 | 7/9 | 43 | 3.8 | 0.12 (0.17) | BIDU 0.11 | +6.8 |
| **B52** large, top 5/month by mean pct (within large) of P/GP own-3y discount and low dilution; needs disc <= -0.20 | +1.7 | -0.8 | 0.49 | 1.02 | 5/8 | 48 | 3.9 | 0.10 (0.17) | BIDU 0.08 | +6.5 |
| **B53** punished & market cap/GP own-3y disc <= -0.40, large | +10.6 | +8.5 | 0.59 | 2.51 | 6/8 | 33 | 2.8 | 0.11 (0.17) | BIDU 0.14 | +23.6 |
| **B54** punished & market cap/GP own-3y disc <= -0.30, large | +8.8 | +5.8 | 0.57 | 2.22 | 6/8 | 43 | 3.4 | 0.11 (0.17) | BIDU 0.10 | +20.8 |
| **B55** punished & 1y GP growth gap (delivered - implied) >= +15pts, large | +7.6 | -6.7 | 0.44 | 1.31 | 7/10 | 65 | 4.6 | 0.29 (0.17) | BIDU 0.07 | +12.0 |
| **B56** [post hoc] punished & market cap/GP own-3y disc <= -0.40, large, USD reporters only | +12.2 | +13.4 | 0.65 | 1.66 | 5/8 | 26 | 2.2 | 0.13 (0.17) | MU 0.20 | +27.2 |

**Promotion check: 0 of 56 pass.** Validation (2022–2023) was therefore not read for any rule. Budget left: 4.

Near misses (criteria failed):
- **B39** market cap/GP ≥ 33% below own 3y median, large: fails only "no company > 10% of events" (BIDU 11%).
- **B53** B39 + punished gate (excess decline ≤ −25%): fails only the concentration test (BIDU 14%).
- B02, B40, B54 (EV/GP variants, looser threshold): fail t ≥ 2.5 and concentration. B22, B25: too few names.

## What the search shows
1. **One effect, and it is not the hypothesis.** Among large caps (≥ $10B), a gross-profit multiple ≥ 33% below the
   company's own 3-year median was followed by +5 to +11 points over 12 months vs other large caps (t 2.2–2.5, precision
   0.56–0.59, 24 months +11 to +24). It does **not** work in mid caps (B18 −8.6; B49 $5–10B +8.1 but median +0.8, precision 0.50, t 0.93) or across all
   sizes (B01 −1.5). Within punished large caps it adds about +6 points to the plain punished gate (B21 +4.1 → B53
   +10.6). It is the D-056 finding (punished large caps rebound) seen through valuation rather than price.
2. **"Cheap while still delivering" made it worse, not better.** Requiring growth and margins to hold up vs the
   company's own history (B31–B34: +1.9 to +2.4), adjusting the discount for growth slowdown (B36–B38: −1.2 to −3.9),
   or growth-guards in general (B15, B24, B27, B30) all weakened the large-cap result. The best names were cheap *and*
   had slowed. This matches D-053 (Intact has the wrong sign): in this universe the market's derating of a slowing
   company tends to overshoot, but "intact business" filters do not pick the winners.
3. **Implied vs delivered growth (reverse DCF) does not work** (B06–B08, B29, B55: +0.6 to +7.6, t ≤ 1.3, precision
   ≤ 0.53). Large gaps mostly flag fast growers whose growth then fades (AMZN tops several lists).
4. **Earnings- and cash-flow-based own-history discounts fail** (B10 −2.8, B43 −1.2, B44 −3.9, composite B05/B17).
   Only gross-profit and sales multiples carry the effect; EBIT and FCF−SBC are too volatile in tech to anchor history.
5. **Own 5-year history is worse than 3-year** (B16 0.0 vs B02 +6.4).
6. **Entry events are weaker than "still in the condition"** (B45 +3.3, B46 +2.8): the first month a company becomes
   cheap vs its history is not the best time; names that stay cheap for months did better. Partly a concentration
   artefact (repeat months of a few names).
7. **Fragility.** About 35–45 distinct companies over 8 years, 2–4 events a month. Chinese ADRs (BIDU, NTES, WUBA, JD,
   WB, QIHU) and semiconductors (MU, AMAT, NXPI) dominate; 2018–2019 cohorts were negative; 2014 counts as a positive
   year on one event. Without the three most-flagged names B39 is +6.0 (t 2.27), B53 +6.4 (t 1.79). A post-hoc
   USD-reporters-only check (B56) raised the excess but fell to 26 names and t 1.66.

## Honest confidence
Low. 56 related rules were tried; the best yearly t (2.53) is about what the maximum of that many correlated tries
produces by chance, and every near miss shares the same 30–40 companies and the same few years. The one consistent
pattern (large caps far below their own gross-profit multiple history, especially when also punished) is a candidate
*ranking input* for the existing D-056 large-cap screen, not a stand-alone high-confidence rule. If the main session
wants to test it further, the cleanest pre-registered candidate is B53 (or B39 with a per-company cap), judged on val
and then the sealed non-tech set — but it has not met this tournament's promotion bar.
