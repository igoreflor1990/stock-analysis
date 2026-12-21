# Team A (T-news): "news vs no-news falls"

Agent T-news, 2026-12-21. Protocol: research/3.6_tournament_protocol.md. Every rule scored with `harness.assess`, logged
with `harness.record(agent="T-news")` in cache/history/variants_log.jsonl.

## Pre-listed first 10 rules (fixed in research/3.6/scripts/A_round1.py before it was run)
P = punished gate (excess decline since the 12-month high ≤ −25%). "Earnings-window days" = trading days −1..+2 around
each earnings event (8-K item 2.02; 10-Q/10-K/20-F if no 2.02 in the 45 days before). Falls are log returns from the
12-month high to the month-end; market part = beta × SPY on the same days; industry part = equal-weight industry ex-stock.
CAR = cumulative return −1..+2 around the last completed earnings event minus beta × SPY.

| # | Rule |
|---|---|
| A01 | P & share of the fall on non-earnings days ≥ 0.75 |
| A02 | P & market-adjusted return on earnings-window days within the fall ≥ 0 |
| A03 | P & last earnings CAR ≥ 0 |
| A04 | P & last earnings CAR ≥ 0 & large (≥ $10B) |
| A05 | P & industry-relative non-earnings-day fall ≤ −15% & industry-relative earnings-day return ≥ 0 |
| A06 | P & market-adjusted earnings-window return ≥ 0 & large |
| A07 | P & share on non-earnings days ≥ 0.75 & last CAR ≥ 0 & 1-year dilution ≤ 2% |
| A08 | negative control: P & market-adjusted earnings-window return ≤ −15% (fall on news; PEAD predicts worse) |
| A09 | P & last CAR ≥ 0 & sum of last two CARs ≥ 0 & large & dilution ≤ 2% |
| A10 | portfolio: within P, top 10 a month by market-adjusted earnings-window return |

## Data built (point-in-time)
- **Event dates** (`scripts/A_events.py` → `cache/history/tournament/A_events.pkl`): SEC submissions for all 462 dev+val
  CIKs, including older pages (`filings.files`, fetched at ≤ 3 requests/s; all main pages were already cached).
  17,262 8-K item-2.02 earnings releases, 17,413 periodic reports, 15,211 6-Ks, 27,526 other 8-Ks. Filings accepted
  ≥ 20:00 UTC count on the next day. 73 companies (foreign 6-K filers) have no 2.02: their earnings dates fall back to
  20-F/10-Q dates only, so their split is rough.
- **Fall decomposition** (`scripts/A_features.py` → `A_features.pkl`, 28,460 company-months): log fall from the
  12-month high to the month-end split into earnings-window days (−1..+2) vs other days, and each into beta × SPY,
  equal-weight industry ex-stock, and residual; plus all-filing ("any news") days; CAR of the last three earnings
  events; number of events inside the fall.
- **Earnings surprises** (`scripts/A_sue.py` → `A_sue.pkl`): from SEC XBRL, quarterly revenue and diluted EPS, current
  and year-earlier quarter taken **from the same (first) filing that reported the quarter** (so splits and restatements
  can't create fake surprises; checked on AAPL's 2014 split), Q4 = FY − 9M; visible only if filed by the month-end.
  Seasonal-random-walk SUE (8-quarter drift and scale), yoy growth, acceleration. Coverage ≈ 83% of rows.

## Results — pre-listed 10 (dev 2012–2021, vs same-month same-size benchmark, 12 months)
| Rule | Events / names | Excess | Precision | t | Years + | Lose>30% |
|---|---|---|---|---|---|---|
| REF P alone | 5,739 / 344 | −1.5 | 0.43 | −1.3 | 5/10 | 26.5% |
| A01 fall mostly on no-news days | 2,531 / 273 | −3.5 | 0.42 | −1.67 | 5/10 | 30.5% |
| A02 earnings-day return ≥ 0 | 1,621 / 192 | −4.9 | 0.39 | −1.42 | 4/10 | 33.7% |
| A03 last CAR ≥ 0 | 1,670 / 244 | −2.4 | 0.44 | −1.22 | 2/10 | 23.0% |
| A04 last CAR ≥ 0 & large | 352 / 75 | +6.5 | 0.48 | 1.44 | 5/10 | 19.3% |
| A05 industry-rel no-news fall ≤ −15% & earnings-day ≥ 0 | 1,560 / 198 | −4.4 | 0.39 | −1.25 | 4/10 | 34.2% |
| A06 earnings-day ≥ 0 & large | 552 / 73 | +1.8 | 0.43 | 0.56 | 7/10 | 30.6% |
| A07 A01 & last CAR ≥ 0 & low dilution | 423 / 81 | −0.1 | 0.51 | −0.31 | 5/10 | 14.4% |
| A08 control: fall on earnings days ≤ −15% | 2,495 / 221 | −1.7 | 0.41 | −1.08 | 2/10 | 25.3% |
| A09 last two CARs ≥ 0 & large & low dilution | 107 / 28 | +21.1 | 0.63 | 1.84 | 7/10 | 9.3% |
| A10 top 10 by earnings-day return | 1,200 / 194 | −2.8 | 0.44 | −0.99 | 5/10 | 24.2% |

**The family hypothesis fails in this panel.** Falls that happened on no-news days did *worse*, not better (A01, A02,
A05: −3.5 to −4.9 points), the opposite of Chan (2003); falls on earnings days (A08) did no worse than other punished
names. Diagnostics (`A_diag.py`, `A_diag2.py`, rank IC within punished names, dev only, not logged as rules): every
news/no-news measure has |IC| ≤ 0.06 and |t| ≤ 1.6, and inside punished ≥ $2B low-dilution names all are ≈ 0.

## Later rounds (A11–A59, all logged)
- **Revenue surprise (A11–A36).** Revenue growth acceleration and revenue SUE looked useful on dev: A20 (P & ≥ $2B &
  rev acceleration > 0 & revenue SUE > 0 & dilution ≤ 2%) +10.1, t 2.67, 9/10, precision 0.60 and A31 (SUE > 0 only)
  +8.7, t 2.81, 9/10 passed promotion; control with SUE ≤ 0 was −0.3. **All three failed on val**: A20 −10.0, A28 −9.0,
  A31 −4.6, while the SUE ≤ 0 control did +5.4. The binary split was fragile (IC of revenue SUE in that group 0.05, t 0.8).
- **Earnings reaction as the market's test (A37–A41):** nothing (A38 +3.2, t 0.73; A41 +2.3).
- **Earnings dip in large caps (A13, A42, A47–A57):** within punished large caps, a falling quarterly EPS predicted
  *better* returns (IC −0.22, t −3.5 within punished large; `A_diag.py`). This is the reverse of "positive surprise +
  falling price = disconnect": what worked is a temporary earnings dip in a large, non-diluting company.
- **Last family check inside the D-056 universe (A58, A59):** no-news falls +2.3 (t 0.37) vs news-driven falls +5.0
  (t 1.32): the split adds nothing.

## Best rule: A42 "punished large cap in an earnings dip, not diluting"
**Definition (each month-end):** harness eligible universe; market cap ≥ $10B that month; excess decline from the
12-month high (beta × SPY adjusted, panel `excess_decline`) ≤ −25%; 1-year share-count growth (`d_dil_1y`) ≤ 2%;
diluted EPS of the latest quarter filed by the month-end below the same quarter a year earlier, both values from the
first filing that reported the quarter (us-gaap EarningsPerShareDiluted → BasicAndDiluted → Basic; IFRS diluted;
Q4 = FY − 9M; quarter end ≤ 200 days before the month-end).

| | Dev 2012–2021 | Val 2022–2023 |
|---|---|---|
| Events / names / per month | 279 / 39 / 2.5 | 180 / 33 / 7.5 |
| Excess vs same-size benchmark, 12m | **+13.8** | **+11.7** (2022 +19.3, 2023 +4.1) |
| Median event | +9.1 | +1.1 |
| Precision | 0.573 | 0.506 |
| Yearly t / years positive | 2.69 / 8 of 10 | — / 2 of 2 |
| Lose > 30% vs SPY (benchmark) | 6.8% (16.8%) | 12.2% (27.9%) |
| Top name share | 10.0% (CTXS.DL) | 9.4% (ZBRA) |
| 24 months | +30.7, t 3.51, 9/10, precision 0.63 | +10.5, but median −19.5, precision 0.35 |
| promotion_check | **pass** (top-name share exactly at the 10% limit) | **confirms** (same sign, ≥ half of dev) |

Controls: punished large & low dilution without the EPS condition (A45) +5.3 dev (t 2.48) / +2.1 val; with EPS rising
(A46) +2.3 / −8.7. So the EPS-dip split is worth ~10–20 points in both periods.

Neighbours (dev): EPS yoy < −10% (A47) +15.3, t 2.66; EPS SUE < 0 instead (A53) +13.1, t 2.70 (val +11.7, precision
0.53); dilution ≤ 5% (A49) +13.8, t 2.82, 49 names (val +7.7, precision 0.49); dilution ≤ 0 (A50) +3.1, t 0.83 (fewer
names, weak); gate −20% (A51) +9.0, t 2.17; gate −35% (A52) +21.0, 24 names; ≥ $2B instead of large (A48) +4.5, t 1.52
(the effect is a large-cap effect); revenue up vs down (A54/A55) +11.5 / +12.3 (both ~same, so not specifically the
"investment phase"); adding the news split (A56) +16.6 dev but +3.6 val; last CAR ≥ 0 (A57) +22.1 but 23 names.

Robustness slices of A42 (logged with question "tournament-robustness"): without delisted names dev +18.3 (t 3.33) /
val +10.1; without the top-3 names dev +19.6 / val +10.9; first vs second half dev +14.5 / +13.1, val 2022 +19.3 /
2023 +4.1. **By industry:** semiconductors (7 names) +23.5 dev / +20.9 val; hardware and other +21.3 / +13.1;
**software and IT services +3.5 (t 0.05) / +4.7 with median −12.6% on val**: the effect lives in cyclical hardware and
semis (earnings troughs), not software. (Not turned into a rule: chosen after seeing val slices.)

## Search count and honesty notes
- 59 dev rules logged (A01–A59), 7 val reads (A20, A28, A31, A42, A49, A53, A56), 14 robustness slices; plus two
  dev-only IC diagnostic tables (36 signal × group cells), disclosed here.
- A42 was found on the ~42nd try after diagnostics pointed to EPS; with 59 tries a dev t of 2.7 is not significant
  on its own after search adjustment. The independent support is the val confirmation (two years, overlapping
  cohorts) and the stable neighbourhood.
- Precision is ~57% dev / ~51% val: it is a **skewed-winners** effect (a few big rebounds, fewer big losers), not a high
  hit rate. Coverage is narrow (≈ 2–3 names a month on dev; 39 names in ten years) and it overlaps the D-056 Discover
  universe (punished ≥ $10B): A42 is effectively "D-056 universe, keep only those whose latest quarterly EPS is down".
- Point-in-time: SEC values only if filed by the month-end (original filing), prices to the month-end, size bucket from
  that month's cap. No signal month after 2023-12 and nothing under sealed/ or final/ was read.

## Confidence
Low-to-moderate. The news/no-news hypothesis itself is rejected for this universe. A42 is the one rule that passed
dev and confirmed on val with a plausible mechanism (earnings mean reversion at cyclical troughs; Fama & French 2000
on profitability mean reversion), but it rests on ~40 large companies, works mostly in semis/hardware, and has ~50%
precision on val. The sealed non-tech test (cyclical industries) is a fair test of that mechanism.
