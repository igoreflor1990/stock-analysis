# Team C (T-insider): "the people who know the business are buying"

## Pre-listed first 10 rules (written 2026-12-21, before any insider/buyback rule was scored)

Definitions used below (all point-in-time at the signal month-end):
- **Punished** = `excess_decline <= -0.25` (D-038 gate).
- **Insider buyer** = an officer or director (not a 10%-only holder) with a **non-routine** open-market purchase (Form 4
  code P) of >= $25k, **filed** within the last 182 days up to the month-end. Routine = the same insider bought in the
  same calendar month in each of the prior 3 years (Cohen, Malloy & Pomorski 2012), as in `pipeline/insiders.py`.
- **Buyback yield** = SEC `PaymentsForRepurchaseOfCommonStock`, trailing 12 months as filed by the month-end, / market cap.
- **Net dilution** = `d_dil_1y` (panel, 1-year change in share count).

| # | Rule |
|---|---|
| C01 | >= 1 insider buyer (6 months), all eligible names |
| C02 | Punished AND >= 1 insider buyer |
| C03 | >= 2 distinct insider buyers (cluster), all eligible |
| C04 | Punished AND >= 2 insider buyers |
| C05 | Punished AND CEO or CFO non-routine purchase >= $100k (6 months) |
| C06 | Punished AND insider $ bought (6 months) >= 0.01% of market cap |
| C07 | Punished AND buyback yield (TTM) >= 3% |
| C08 | Punished AND buyback yield >= 3% AND net share count fell over 1 year (`d_dil_1y < 0`) |
| C09 | Punished AND >= 1 insider buyer AND `d_dil_1y <= 0` |
| C10 | Large caps (>= $10B) AND punished AND (>= 1 insider buyer OR buyback yield >= 3%) |

Baselines (logged, not counted as candidates): B0 punished; B1 punished large caps.

## Data built (all point-in-time, nothing after 2023-12-31 read)
- **Insider trades:** SEC Insider Transactions Data Sets 2009Q1–2023Q4 (44 new quarterly zips 2009–2019 downloaded to
  `cache/insider/`, ≤ 1 request/s, one at a time; 2009–2011 used only to classify 2012+ trades as routine). Issuers = all
  462 CIKs in the dev+val panel, **including 154 companies that stopped trading (111 of them have officer/director
  buys)**. 5,920 officer/director open-market purchases on 324 issuers; 3,541 non-routine ≥ $25k in 2012–2023; routine
  share 1%. Sales (code S) by officers/directors kept for net-buying measures. A trade counts from its **filing date**.
  → `cache/history/tournament/C_trades.pkl`, features per (company, month) in `C_features.pkl`.
- **Buybacks/dividends:** `PaymentsForRepurchaseOfCommonStock` (fallback `PaymentsForRepurchaseOfEquity`) and dividends
  paid, TTM as filed by each month-end (USD only; a TTM older than 456 days counts as 0) → `C_buyback.pkl`.
  Buyback yield = TTM repurchases / market cap.

## Results on dev (2012–2021, 398 companies incl. 137 that stopped trading; 12-month return vs same-month, same-size peers)
54 rules logged (49 dev incl. 2 baselines, 5 val). Key rows (ex = excess vs benchmark per year; prec = share beating it):

| Rule | events | names | ex | prec | t | yrs + | lose30 | promote |
|---|---|---|---|---|---|---|---|---|
| B0 punished (baseline) | 5,739 | 344 | −1.5 | 0.43 | −1.3 | 5/10 | 0.27 | – |
| C02 punished & ≥1 non-routine O/D buyer 6m (D-047 bonus) | 1,016 | 134 | −0.8 | 0.49 | −0.4 | 3/10 | 0.21 | no |
| C04 punished & ≥2 buyers | 357 | 58 | −3.4 | 0.50 | −0.9 | 5/10 | 0.22 | no |
| C05 punished & CEO/CFO ≥ $100k | 389 | 66 | −3.4 | 0.50 | −0.6 | 4/10 | 0.21 | no |
| C07 punished & buyback yield ≥ 3% | 1,199 | 110 | +3.0 | 0.47 | 0.8 | 6/10 | 0.13 | no |
| C08 C07 & share count fell | 749 | 81 | +3.2 | 0.51 | 1.0 | 8/10 | 0.09 | no |
| C11 large & punished & ≥1 buyer | 261 | 43 | +8.1 | 0.56 | 1.7 | 6/10 | 0.15 | no |
| **C24 punished & insider $ bought > $ sold, 6m** | 386 | 69 | **+7.6** | **0.60** | **2.87** | 8/10 | 0.14 | **yes** |
| C25 = C24 in large caps | 89 | 19 | +20.3 | 0.72 | 4.05 | 8/10 | 0.06 | no (19 names) |
| C27 C24 with 3m window | 358 | 81 | +1.6 | 0.55 | 0.6 | 4/10 | 0.17 | no |
| C28 C24 with 12m window | 245 | 46 | +10.9 | 0.60 | 3.85 | 9/10 | 0.16 | no (BDC 10.2%) |
| C29 C24 with −20% gate | 420 | 72 | +6.4 | 0.58 | 2.72 | 8/10 | 0.14 | yes |
| C30 C24 with −35% gate | 278 | 58 | +8.9 | 0.62 | 2.44 | 8/10 | 0.13 | no (t) |
| C31 C24 & bought ≥ $100k | 357 | 65 | +9.0 | 0.60 | 3.27 | 8/10 | 0.12 | yes |
| C32 C24 with bought > 2× sold | 334 | 62 | +9.7 | 0.60 | 2.70 | 9/10 | 0.14 | yes |
| C33 net $ buying, no punished gate | 639 | 86 | +3.8 | 0.54 | 1.7 | 6/10 | 0.15 | no |
| C39 C24 & no O/D sales at all | 174 | 38 | −0.6 | 0.52 | 0.7 | 6/10 | 0.21 | no |
| C41 ≥ $5B & C24 | 150 | 31 | +18.1 | 0.68 | 2.87 | 8/10 | 0.08 | no (STX 11%) |
| C45 C24, first month of each episode only | 87 | 69 | +0.2 | 0.56 | 0.6 | 6/10 | 0.17 | no |

C24 by size (dev): small +4.3 (22 names), mid +4.0 (40), large +20.3 (19). Without companies that stopped trading
+6.3 (t 2.16); without the 5 most frequent names +14.3. 24 months +15.8 (t 2.44, 7/10). Placebo (net-buy flag shuffled
among punished names within each month, 300 draws): observed +7.6 above every draw (placebo mean −1.9, 95th pct +3.0),
but the shuffle ignores that the same company is flagged in consecutive months, so this overstates significance.
Episode view: 87 episodes; mean of episode averages +9.5, 61% positive; first flag month +3.2, later months stronger
(months 4–6 +10.3, 7+ +21.3), i.e. the edge builds while insiders keep net-buying a stock that stays punished.

## Validation (2022–2023; primary = C24, declared before the run; C29/C31/C32 read as neighbours only)
| Rule | events | names | per month | ex | prec | median | lose30 (punished base 0.36) | 24m ex | 2022 / 2023 |
|---|---|---|---|---|---|---|---|---|---|
| C24 | 275 | 62 | 11.5 | **+4.1** | 0.50 | −0.3 | 0.31 | **−7.8** (prec 0.33) | +3.3 / +4.9 |
| C29 | 295 | 63 | 12.3 | +4.0 | 0.50 | −0.3 | 0.31 | −5.1 | +2.8 / +5.1 |
| C31 | 265 | 60 | 11.0 | +2.5 | 0.49 | −1.1 | 0.31 | −7.8 | −0.6 / +5.6 |
| C32 | 236 | 55 | 9.8 | +4.2 | 0.50 | +0.7 | 0.29 | −8.6 | +6.3 / +2.0 |

C24 meets the letter of the val bar (same sign, +4.1 ≥ half of +7.6) but **not its spirit**: precision falls to 50%,
the median event is flat, the 24-month result is negative, and only 2 years exist (no yearly t). Large-cap slice of C24
in val: +8.8, precision 0.60 (19 names) — the most consistent piece across both periods, but too few companies to pass.

## What did not work
- The D-047 insider bonus as defined (≥ 1 non-routine O/D buyer, 6m): **zero effect over 2012–2021 with delisted names**
  (−0.8, t −0.4). The strong 2020–2023 survivor result (R3a) does not generalise. More buyers, CEO/CFO buyers,
  officer-only buyers, stake increase ≥ 10–25%, 3-month window: all ≈ 0 or negative.
- Buybacks during the fall (yield ≥ 3%, acceleration, net share reduction) and dividend initiations/increases: small
  positive excess (+1 to +3), not significant, but **clearly fewer big losers** (lose30 0.09–0.13 vs 0.27).
- Combining insiders with buybacks or low dilution narrowed the sample without raising t.

## Honest confidence
Low-to-moderate. The only promotable signal is "insiders net buyers in dollars" while punished (C24); its neighbours
agree on dev, but it is found after ~25 tries, depends on repeated months of ~87 episodes, its count-based twin (C21:
buyers ≥ sellers) shows nothing, and validation is weak (precision 50%, 24m negative). The large-cap version is the most
consistent across 2012–2023 but rests on ~19–31 companies. Not a high-confidence rule; at most a supporting label.
Scripts: `research/3.6/scripts/C_*.py`.
