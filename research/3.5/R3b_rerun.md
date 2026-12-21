# R3b: T2 (technicals) and R2a (disconnect) rerun on the full panel, plus the pre-registered V7 test

Agent R3b, 2026-12-21. Protocol: research/3.5_validation_protocol.md, including the 2026-12-21 section on companies that stopped trading. Scoring: pipeline/evaluate.py (reads panel_full.pkl). Every result is logged to cache/history/variants_log.jsonl with agent "R3b": 328 lines. Of those, 314 rerun T2/R2a's pre-listed variants, 8 are the pre-registered V7 test and the rest are descriptive or post-hoc lines, marked as such.

## What changed in the data
- The panel now includes companies that stopped trading (`.DL` symbols). Exit rule: sold at the last price, then SPY. Bankruptcies and unexplained delistings take a further −30%.
- Punished eligible stock-months: **dev 5,739** (was 4,201), of which 1,743 are delisted (108 companies). **Val 3,011** (was 2,697), of which 359 are delisted (49 companies).
- Most delisted punished rows were **takeovers**:

  | Exit reason | Dev rows | Val rows |
  |---|---|---|
  | Acquired | 1,499 | 307 |
  | Taken private | 181 | 39 |
  | Bankruptcy | 14 | 3 |
  | Reason not identified | 49 | 10 |

- Their 12-month left tail is *smaller* than the survivors' (lose more than 30% vs SPY: 22.6% vs 28.1% dev; 29.5% vs 37.1% val). Adding them mainly adds takeover outcomes, not disasters.
- Industry for `.DL` names comes from SEC SIC codes (`pipeline/delisted_panel.industry_map`). Each gets the most common Yahoo industry among today's companies with the same 4-digit SIC, else the same 3-digit SIC. No eligible `.DL` row ended up "Unknown".
- Universe-level outcomes fell. The eligible universe's 12-month excess return over SPY is now +4.8% dev (was +6.7%) and −3.7% val.

## How the scripts were adapted (same pre-listed variants)
- `R3b_features.py`: the same features as T2_features. Daily prices come from `delisted_panel.daily_prices()`, cut at 2023-12-31, with rows from panel_full. Output: cache/history/r3b_features.pkl.
- `R3b_common.py`, `R3b_q1q2.py`, `R3b_q3.py`, `R3b_q4q5.py` and `R3b_posthoc.py` are copies of the T2 scripts.
  - Prices now come from `daily_prices()` (SPY included).
  - Change to the waiting test (V4.4): a company that stopped trading before the wait ended counts as never bought by the waiter (SPY, excess 0). The buy-now side takes its exit-adjusted x_12m. This affected 5 dev and 3 val rows.
- `R3b_derive.py`, `R3b_test.py` and `R3b_r2a_posthoc.py` are copies of the R2a scripts.
  - Fundamentals at the peak use SEC company facts as filed by the peak date (`sec.as_of`). They are read from the on-disk cache, the same file `sec.company_facts(cik)` returns.
  - Coverage of fundamentals at the peak is 86% for delisted rows vs 90% for survivors in dev, and 77% vs 91% in val.
  - The industry index now includes delisted members. A member that stops trading inside a window follows the exit rule (last price, then SPY, −30% for bad exits), so the industry index is no longer survivor-only.
- `R3b_v7.py`: the round-3 pre-registered V7 test.
- No hold-out signal months or post-2023 daily prices were read. pipeline/, config.toml and the decision files were not modified.

## 1. Round-1/2 conclusions vs the full panel (punished set, 12-month excess vs SPY; IC with yearly t on dev, val IC)

| Round-1/2 conclusion | Was (survivors) dev / val | Now (full) dev / val | Verdict |
|---|---|---|---|
| T2 Q1: 12-1 momentum has no signal within punished names | −0.011 (t −0.48) / +0.040 | −0.024 (t −0.77) / +0.036 | **Holds** |
| T2 Q1: no reversal (1m, 3y, 3y skip 1y) | ±0.04, signs flip | 1m +0.007 / −0.040; 3y −0.037 / −0.079; 3y skip −0.014 / −0.093 | **Holds** |
| T2 Q2: agreed Stabilization inputs don't predict | all \|IC\| ≤ 0.026 | 21d/200d +0.032 (t 1.27) / +0.012; 50d slope +0.020 / −0.001; vs industry +0.029 (t 1.41) / −0.014; vol easing −0.016 / +0.021 | **Holds** (slightly positive on dev, flat on val) |
| T2 Q2: bouncing off the 3-month low is a mild negative | −0.059 (t −2.60) / −0.115 | −0.060 (t −3.14) / −0.109 | **Holds, stronger** (residual after volatility, post-hoc: −0.031, t −2.16 / −0.077) |
| T2 Q2: 3-month volatility is the main left-tail separator | −0.103 (t −1.97) / −0.111; lose >30% calmest vs most volatile fifth 15/43, 21/43 | −0.127 (t −2.43) / −0.106; 12/41, 22/42; median dev −0.1% → −19.7% | **Holds, now clears t ≈ 2**. Means are not monotone: dev Q1→Q5 +3.4, +4.9, +3.1, +4.9, −3.9; val −5.6, −7.9, −14.9, −13.4, −7.0 |
| T2 Q3: labels don't separate (Balanced Basing + Recovering vs rest) | +0.8 pts (t 0.35) / −4.0 | +1.2 (t 0.46) / −1.9; Recovering +4.1 (t 1.0) / −1.7 | **Holds** |
| T2 Q3: Strict and Loose thresholds no better | — | Strict +1.4 / −2.9; Loose +2.0 / −1.7 | **Holds** |
| T2 Q3: price-only falling-knife flag (A1) not supported | −1.2 pts (t −0.44) / +2.2 | −6.0 (t −2.06) / **+4.5**; 24m −7.8 (t −1.93) / +13.1 | **Changed on dev, reversed on val**: still fails the rule, so A1 stays out |
| T2 Q4: Stabilization score has no index weight (D-011 B) | V4.1 +0.013 (t 0.41) / −0.012; incremental −0.005 / −0.063 | V4.1 +0.043 (t 1.98) / −0.012; incremental (V4.2) +0.028 (t 0.86) / −0.044; blend 0.034→0.038 dev, 0.022→0.021 val | **Holds** (dev rises, val doesn't, no incremental value). Least-stable fifth lose >30%: 34% vs 23–26% dev; 38% vs 33–37% val |
| T2 Q4: waiting for Basing/Recovering neither helps nor hurts | −1.5 pts (t −1.04) / +2.5 | −0.8 (t −0.71) / +2.3; lose >30% buy now vs wait 25.4→24.0% dev, 41.2→36.0% val | **Holds** |
| T2 Q5: punished set trails the universe; judge on 24 months | 12m −2.4 / −6.2 pts vs universe | 12m −2.5 / −6.0; per-year at 6/12/24m: dev +0.3 / +2.3 / +4.3%; val −12.0 / −9.7 / −5.7% | **Holds** |
| T2 Q5: excluding the most volatile fifth (technicals view) fails the rule on means but trims the tail | 12m +1.6 / −1.1 pts | 12m +1.7 / −0.6; 24m +1.75 / −3.8; lose >30% 26.5→22.6% dev, 36.2→34.7% val | **Holds**: fails on means in val, tail cut is modest. R2b adopted this filter in the portfolio setting (D-054), which this rerun does not cover; the R2b rerun decides it |
| R2a Q1: disconnect V1 (gross profit) predicts worse returns | −0.098 (t −1.91) / −0.075 | **−0.126 (t −2.95)** / −0.068; lose >30% 17% → 40% bottom to top fifth (dev) | **Holds, stronger** |
| R2a Q1: V2 revenue / V3 rank disconnect | −0.072 (t −1.46) / −0.067; −0.089 (t −1.72) / −0.087 | −0.093 (t −2.10) / −0.065; −0.102 (t −2.50) / −0.082 | **Holds, stronger** |
| R2a Q1: fundamentals since the peak (F) add nothing | −0.002 / −0.034; with depth held fixed −0.001 | −0.063 (t −1.16) / −0.025; with depth held fixed −0.061 (t −1.11) / −0.010 | **Holds** (now leans the wrong way) |
| R2a Q1: V5 "improved while the price fell", possible descriptive label | +2.7 pts (t 0.46) / +4.4 | **−1.7 (t −0.37)** / +4.6; lose >30% 29.1 vs 24.6% dev; 24m +8.8 (t 1.09) / +8.5 | **Changed**: the dev sign flipped and the label case weakens |
| R2a Q2: sector-wide share V6 fails on dev | −0.016 (t −0.10) / +0.095 | −0.032 (t −0.93) / +0.109 | **Holds** |
| R2a Q2: V7 company-specific part positive in both periods, below the bar | +0.051 (t 1.73) / +0.107 | +0.043 (t 1.61) / +0.119 | **Holds** (see section 2) |
| R2a Q2: V8 "sector-wide sell-off" label fails on dev | −5.0 pts (t −0.91) / +10.3; 24m −12.2 (t −2.11) | +0.2 (t −0.2) / +8.9; 24m +16.8 (t 1.74) / +35.5 | **Changed on dev** (no longer negative) but **still fails the bar**. 5.1% of dev rows (was 6.8%); 2022 is still the only episode |
| R2a Q3: Dilution alone (reference) | +0.105 (t 1.75) / +0.090 | **+0.107 (t 2.11)** / +0.078; lose >30% least- vs most-diluting fifth 14 vs 31% dev, 23 vs 44% val | **Holds, now clears t ≈ 2** |
| R2a Q3: disconnect hurts Dilution (V9, V11) | V11 −0.123 (t −2.10) / −0.089 | V9 −0.086 (t −2.54) / −0.064; V11 −0.104 (t −2.71) / −0.080 | **Holds** |
| R2a Q3: sector share adds nothing to Dilution (V10, V12) | V12 −0.022 / +0.038 | V10 −0.046 (t −1.13) / +0.104; V12 −0.037 (t −1.54) / +0.042 | **Holds** |
| R2a: what the falls are made of | dev: market +9.9, industry −3.6, company −38.8; val: −3.5 / −16.3 / −28.1 | dev: market +10.1, industry −3.9, company −38.7; val: −3.5 / −14.7 / −29.5. Mostly sector-wide: 5.1% dev / 39.9% val | **Holds** |

No conclusion reversed in a way that changes a decision. Four results moved:
- The A1 knife flag and V8 changed on dev, but both still fail the decision rule.
- V5 lost its weak dev support.
- Dilution alone and 3-month volatility now clear t ≈ 2 on dev, and both have the same sign on val.

## 2. Round-3 pre-registered test: V7, the company-specific part of the fall

V7 is the fall since the 12-month high, minus beta × SPY, minus the industry's equal-weight move (excluding the stock). Higher V7 means a smaller company-specific fall. The test runs within punished names, on 5,580 dev rows (1,743 delisted) and 2,972 val rows (359 delisted).

| Variant | Dev | Val (2022, 2023) | Decision rule |
|---|---|---|---|
| **(a) V7 alone**, IC x_12m | +0.043, **t 1.61**, 7 of 10 years positive | +0.119 (+0.169, +0.068) | Positive in both periods, **below t ≈ 2 → not adopted** |
| Mean x_12m by fifth, largest → smallest company-specific fall | −0.9, +3.6, +3.0, +1.2, +4.2 (spread +5.2) | −13.0, −12.0, −10.8, −5.9, −6.3 (spread +6.7) | |
| Lose >30%, largest vs smallest company-specific fall | 33.7% vs 24.7% | 43.9% vs 29.8% | |
| (a) 24-month IC | +0.098 (t 3.32; overlapping windows overstate this t) | +0.104 | |
| **(b) Amber flag: bottom fifth of V7** (19% of punished names) | −4.8 pts vs other punished, **t −1.57**, 7 of 10 years negative | −4.3 pts (2022 −13.3, 2023 **+4.7**) | Mean effect **below the bar** |
| (b) Median outcome, flagged vs rest | −14.6% vs −3.8% | −24.6% vs −13.8% | |
| (b) Lose >30%, flagged vs rest | **34.9% vs 24.4%** | **44.1% vs 34.2%** | Left-tail separation is consistent (+10 points in both periods) |
| (b) 24-month mean, flagged vs rest | −8.4 pts (t −1.0) | −14.6 pts | |
| (b) Delisted share, flagged vs rest | 36% vs 30% | 10% vs 13% | |
| **(c) 50/50 Dilution + V7 vs Dilution alone**, IC difference | **−0.004 (t −0.30)** | +0.050 (+0.058, +0.041) | **Fails on dev → not adopted** |
| (c) IC, combined vs Dilution alone (same rows) | 0.096 (t 2.54) vs 0.100 (t 1.99) | 0.121 vs 0.071 | |
| (c) 24-month IC difference | +0.023 (t 0.78) | +0.058 | |
| (c) Lose >30%, top fifth, combined vs Dilution alone | 17.8% vs 14.3% | 25.6% vs 23.7% | |

Descriptive checks (not a basis for any decision):
- **On survivors only, V7's dev IC is +0.060 (t 1.57); on the full panel it is +0.043.** Adding delisted names slightly *weakened* V7. R2a had expected the opposite, but delisted punished names are mostly takeovers.
- V7's average rank correlation with the depth of the fall is −0.75 dev / −0.67 val.
- With depth held fixed (post-hoc rerun), V7's coefficient is +0.029 (t 0.49) dev and +0.108 val.
- Next to Dilution, V7's coefficient is +0.039 (t 1.26) dev and +0.096 val.

**Recommendation:**
- **(a) and (c): do not adopt.** V7 stays out of the score, and Dilution alone stays the stronger and simpler signal. The 50/50 combination is no better than Dilution on dev.
- **(b): show a descriptive amber label** such as "large company-specific fall (bottom fifth)" on the stock page and in Watchlist, with no cap or exclusion. This follows D-053's treatment of trap rules that separate the left tail but not the mean reliably. The flagged fifth loses more than 30% vs SPY about 10 points more often in both periods, and its median is about 11 points lower. But the mean effect has t −1.57 on dev and turned positive in 2023.
- Keep the market / industry / company split of each fall on the stock page as context (D-054 unchanged).

## Caveats
- **Survivorship is reduced, not removed.** 104 names Tiingo lacks (mostly 2012–2013 exits) and 55 reused tickers are still missing. Only 17 punished delisted rows are bankruptcies, and 86% are acquisitions. The added names mainly bring takeover premiums, which flatter "buy the beaten-down name" results, so true disasters may still be under-represented.
- Validation is two calendar years (2022–2023), so there is no yearly t there. The check is "same sign and not worse".
- 12- and 24-month windows overlap, and 24-month t-statistics overstate certainty.
- About 328 logged lines in this round across about 40 signals; a single \|t\| ≈ 2 is roughly what chance produces at this count.
- The fundamentals proxy in T2 Q4 is a stand-in, not the real index.
- Industry for delisted names is mapped from SIC, which is coarser than Yahoo's labels. Their industry index membership uses the same rules as survivors.
- The waiting-test change and the industry-index exit-rule extension are adaptations needed for delisted names. Both are described above.
- The high-volatility filter's portfolio effect (R2b, D-054) is not re-tested here.

## Files
- Scripts: research/3.5/scripts/R3b_features.py, R3b_common.py, R3b_q1q2.py, R3b_q3.py, R3b_q4q5.py, R3b_posthoc.py, R3b_derive.py, R3b_test.py, R3b_r2a_posthoc.py, R3b_v7.py
- Tables: cache/history/r3b_features.pkl, r3b_q1q2.csv, r3b_q3.csv
- JSON and stdout: /private/tmp/claude-501/s/807778857753/scratchpad/r3b_r2a_results.json, r3b_r2a_posthoc.json, r3b_v7.json, r3b_*.out
- To run: `cd "/Users/igorflor/Claude/Claude Code/stock-analysis" && PYTHONPATH=.:research/3.5/scripts .venv/bin/python research/3.5/scripts/R3b_<name>.py`. Run R3b_features before the T2 scripts, and R3b_derive before R3b_test, R3b_r2a_posthoc and R3b_v7.
