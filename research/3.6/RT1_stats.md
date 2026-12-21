# Red team 1 (RT-stats): trying to break A42, C24/C25, B53 and BASE

Agent RT-stats, 2026-12-21. Dev = signal months 2012–2021; val = 2022–2023, read only for rules the teams had already
read there (BASE = A45 control, A42, A49, A53, C24, C25 slice) plus one pre-listed combination that passed dev
(X3). Nothing from 2024+, `sealed/` or `final/` was read; `evaluate.final_check` was not called.
Scripts: `research/3.6/scripts/RT1_*.py`. Derived files: `cache/history/tournament/RT1_*`. 127 RT-stats lines plus
8 null summaries in `cache/history/variants_log.jsonl` (questions `tournament-redteam`, `tournament-redteam-null`).
Numbers are points of 12-month return vs the same-month, same-size eligible average unless stated.

## 0. Rebuilding the search
`RT1_capture.py` re-ran every team round script with `harness.assess/record` intercepted (no log writes, no val
frames) and saved each rule's exact flagged (company, month) rows: **219 dev rules** (T-news 59, T-value 56,
T-momentum 55, T-insider 49); all 219 reproduce the logged excess and t exactly. This lets the null apply the *same*
permutation to all 219 rules in each draw, so the "best of 219" keeps the real overlap between tries.
Not counted: the ~700 variants of the 3.5 study that produced BASE itself (D-053..D-056).

**Null used:** company-label permutation inside (month, size) cells with one random key per company per draw: each
company takes the outcomes of a donor company, and 86% of consecutive company-months keep the same donor, so flag
episodes keep their overlapping-outcome structure; cell means are preserved exactly.

## 1. Search-adjusted significance (dev)
Unconditional null (5,000 draws, t-based; 3,000 draws, excess z-based):

| | observed | null median / 95th | p |
|---|---|---|---|
| best yearly t of 219 rules (C25) | 4.05 | 2.95 / 5.00 | **0.15** |
| best t among rules with ≥ 30 names, top name ≤ 10% (D50) | 3.81 | 2.74 / 4.62 | 0.14 |
| best excess among those rules | +18.2 | +12.2 / +21.4 | 0.12 |
| best excess z of 219 (A57) | 3.72 | 2.67 / 4.17 | 0.11 |
| number of rules passing the promotion bar | **23** | 0 / 2 (mean 0.4) | **< 0.0002** |
| at least one rule passes by chance | | | 22% |

Per candidate (single-rule p; Westfall-Young max-t over 219; max-t within own team; excess-z adjusted over 219;
episode level = one observation per flag episode):

| | excess | t | p single (t) | p adj max-t 219 | p adj own team | p adj excess-z 219 | episodes: n, mean, % > 0, p | company-bootstrap 5th pct |
|---|---|---|---|---|---|---|---|---|
| BASE | +5.3 | 2.48 | 0.019 | 0.73 | – | 0.93 | 208, +8.3, 60%, 0.003 | +0.0 |
| A42 | +13.8 | 2.69 | 0.006 | 0.63 | 0.27 | 0.32 | 94, +14.7, 65%, 0.001 | +5.9 |
| A53 | +13.1 | 2.70 | 0.006 | 0.63 | 0.27 | 0.27 | 99, +14.8, 66%, 0.001 | +5.5 |
| A49 | +13.8 | 2.82 | 0.008 | 0.57 | 0.23 | 0.19 | 116, +13.7, 65%, 0.001 | +7.5 |
| C24 | +7.6 | 2.87 | 0.007 | 0.54 | 0.20 | 0.94 | 115, +11.5, 59%, 0.002 | +1.9 |
| C25 | +20.3 | 4.05 | 0.0004 | 0.15 | 0.04 | 0.46 | 33, +15.4, 67%, 0.008 | +11.7 |
| B53 | +10.6 | 2.51 | 0.014 | 0.71 | 0.35 | 0.98 | 65, +7.5, 58%, 0.10 | +0.8 |
| B39 | +5.8 | 2.53 | 0.019 | 0.70 | 0.34 | 1.00 | 77, +13.4, 62%, 0.009 | −0.2 |

**Reading:** no single rule is beyond what the best of 219 correlated tries produces by chance. What chance does
*not* produce is 23 rules clearing the bar: the "punished + low dilution (+ something)" family has a real common
component. That common component is close to BASE, so the useful question is whether a refinement beats BASE.

Conditional nulls (permute only inside cells that keep the BASE effect; excess z, 3,000 draws):

| p adj (max z over 219) | A42 | A53 | A49 | C24 | C25 | B53 |
|---|---|---|---|---|---|---|
| N2 cells (month, size, punished, dilution ≤ 2%) | **0.017** (z 4.1) | 0.002 | 0.06 | 0.31 | 0.86 | 1.00 |
| N4 = N2 + cyclical-industry split | **< 0.001** (z 5.4) | < 0.001 | 0.011 | 0.50 | 0.87 | 1.00 |
| N3 cells (month, size, industry), t-based | 0.86 (single 0.013) | 0.86 | 0.80 | 0.78 | 0.23 | 0.92 |

Caveat on N2/N4: the best BASE refinement under N2 was A29 (BASE & revenue surprise & acceleration, z 5.6) whose
parent A20 failed val (−10.0). Cell permutation ignores co-movement among the names a rule selects, so these z
overstate; the time-series paired tests in section 2 (yearly t ≈ 1.8–2.1) are the conservative read.

## 2. Incremental value over BASE (dev unless noted)
BASE = punished & ≥ $10B & d_dil_1y ≤ 2% (BASE_f with the volatility and acquisition filters adds +0.1, t 0.12).

| | vs BASE, same month & size (paired) | vs BASE rows the rule does not flag | vs BASE, same industry (non-flagged BASE rows) | within-parent permutation p | val vs BASE |
|---|---|---|---|---|---|
| A42 | +8.2, t 2.06, 8/10 | +12.8, t 1.75, 7/10 | **+34.8, t 3.38, 8/8** (90 events, 29 names) | < 0.0005 (null +4.4, 95th +8.0) | +9.6 (2/2 yrs) |
| A53 | +7.4, t 2.03 | +14.2, t 1.97 | +26.2, t 2.30 | < 0.0005 | +9.6 |
| C24 | +8.5, t 1.95 | +10.1, t 2.07 | +14.6, t 2.83 (217 ev) | 0.004 (parent = punished) | +6.7 |
| C25 | +14.1, t 2.72 | +16.4, t 2.72 | **−0.8, t 0.07** (33 ev) | 0.0075 (parent = punished large) | +6.7 |
| B53 | **+3.4, t 0.45, 4/8** | +4.1, t 0.56 | +8.3, t 0.90 | **0.12** | not read |
| B39 | −1.3, t −0.63 | −0.8 | +4.4, t 1.41 | 0.20 | not read |

**Is A42 just BASE + a cyclical tilt? No.** Cyclical = semiconductors, semi equipment, hardware, communication
equipment, consumer electronics. A42 is 53% cyclical vs BASE 46%. BASE's own edge is mostly cyclical (cyclical +7.9,
t 2.67; non-cyclical +2.9, t 0.76). The EPS-dip condition adds inside both groups: cyclical A42 +16.4 vs cyclical BASE
with EPS up/missing +5.1; non-cyclical A42 +14.2 (t 1.95) vs non-cyclical BASE with EPS up/missing −0.7. On val,
non-cyclical A42 +14.4, cyclical +13.2. Against an industry-adjusted benchmark (same month, size, industry, ≥ 3 peers)
A42 weakens to +9.3, t 1.05 on dev (205 of 279 events have peers); val +10.2.
C24's edge is non-cyclical only (cyclical part −4.3; non-cyclical +11.7, t 2.8); its industry-adjusted excess holds
(+7.0, t 2.86). B53's edge is cyclical only (cyclical +30.3 with MU 39% of events; non-cyclical +1.7, t 0.97).

## 3. Stability (dev)
| | A42 | C24 | C25 | B53 | BASE |
|---|---|---|---|---|---|
| neighbours (±1 step on every threshold) | 8/8 positive, +9.0 to +18.1, t 2.02–2.86 | 5/6 ok; **91-day window +1.6, t 0.61** | 8/8 positive, t 1.44–5.51 (365d t 1.44; $20B 9 names) | 6/6 positive; floor $5B t 1.56, $20B t 1.04 (3/6 yrs) | gate −20% +3.1, dil ≤ 1% +3.9 t 1.07 |
| 2012–16 / 2017–21 | +14.5 (t 1.75) / +13.1 (t 1.88) | +6.3 / +8.7 | +21.6 (6 names) / +19.5 | +19.6 (9 names) / **+6.2, t 1.24** | +7.4 / +3.3 (t 1.39) |
| leave-one-year-out min | +10.9 / t 2.23 | +5.8 / t 2.41 | +17.0 / t 3.51 | +6.8 / t 2.0 | +3.7 / t 2.04 |
| without top 3 / top 5 names | +19.6 / +21.6 | +12.7 / +14.3 | +18.9 / +16.0 (t 1.68) | +6.4 / +4.8 (t 1.54) | +7.4 / +8.1 |
| without delisted | +18.3, t 3.33 | +6.3, t 2.16 | +16.5, t 2.98 | +15.4, t 1.93 | +8.6, t 3.04 |
| entry month only (first of episode) | +9.0, t 1.88 (val +2.7, prec 0.44) | +3.0, t 1.45 | +12.2, t 2.24 (val −2.8) | +2.8, t 1.03 | +2.3, t 0.62 |
| 24 months | +30.7, t 3.51 | +15.8, t 2.44 (val −7.8) | +26.0, t 3.0 (val −19.2) | +23.6, t 2.92 | +14.4, t 5.14 |
| after 0.5% round trip / capped at +100% | +13.3 t 2.59 / +11.8 t 2.67 | +7.1 / +6.7 | +19.8 / +20.3 | +10.1 / +9.1 | +4.8 / +4.5 |

Every candidate is stronger in months a name *stays* flagged than at entry; under a live screen that is fine (the name
stays on the list), but it means the edge is slow and builds over the episode.

## 4. Overlap and combinations (pre-listed X1–X3)
Dev company-months shared: A42∩C25 33 (12% of A42, 37% of C25; 11 names); A42∩B53 20 (5 names); B53∩C25 6; all
three 2. The three signals mostly pick different events.
- X1 two-of-three in punished ≥ $10B: +29.2, t 3.55, precision 0.78, but 55 events / 14 names, HPQ 25%: fails the bar.
- X2 A42 & P/GP discount: 20 events / 5 names: fails.
- X3 any-of-three: dev +10.9, t 4.10, 10/10, 68 names: **passes dev, fails val** (+1.0, precision 0.45; 2023 −2.1).
Requiring agreement raises precision but leaves too few companies; the union dilutes. No combination is recommended.

## 5. Val 2022–2023 (same-rule reruns)
| | events / names | excess | median | precision | 2022 / 2023 | 24m | lose > 30% |
|---|---|---|---|---|---|---|---|
| BASE | 454 / 65 | +2.1 | −3.3 | 0.46 | +10.4 / −6.1 | +2.7 (median −20) | 19% |
| A42 | 180 / 33 | +11.7 | +1.1 | 0.51 | +19.3 / +4.1 | +10.5 (median −19.5, precision 0.35) | 12% |
| A53 | 186 / 37 | +11.7 | +3.1 | 0.53 | +17.3 / +6.2 | +9.5 | 11% |
| A49 | 267 / 48 | +7.7 | −0.7 | 0.49 | +8.7 / +6.7 | −3.2 | 17% |
| C24 | 275 / 62 | +4.1 | −0.3 | 0.50 | +3.3 / +4.9 | −7.8 | 31% |
| C25 | 89 / 19 | +8.8 | +14.6 | 0.60 | +10.4 / +7.2 | −19.2 (0/2 yrs) | 18% |

## Addendum after RT-audit (research/3.6/RT2_audit.md), `RT1_focus.py`
- **Corrected data:** C24 dev is +6.8, t 2.23 after the Form 4 fixes and counting Z/ZG once, so it **fails promotion**.
  B53 dev is +7.9, t 1.68 after the ADR market-cap fixes, so it **fails**. A42 is unchanged (+13.8, t 2.71; val
  +11.7) and RT-audit found no look-ahead. **C25 on the cleaned Form 4 data is unchanged** (dev 88 events / 18
  names, +20.8, t 4.05, precision 0.73; val +8.8, precision 0.60). RT-audit also notes that some "director" buyers
  are activist or PE funds; that is a definition question, not a bug.
- **A42 neighbours overlap:** A53 shares 269 of A42's 279 dev events, and A49 contains all of them. They are one
  signal, not three.
- **Stability of A53 / A49** (dev):

  | | A53 | A49 |
  |---|---|---|
  | 2012–16 / 2017–21 | +15.9 (t 2.2) / +10.4 (t 1.46) | +14.8 (t 1.7) / +12.9 (t 2.28) |
  | leave-one-year-out min | +10.3 / t 2.24 | +10.7 / t 2.36 |
  | without top 3 / top 5 | +19.1 / +21.4 | +17.2 / +16.6 |
  | without delisted | +16.7, t 3.22 | +17.0, t 3.17 |
  | entry month only | +8.4, t 2.01 | +7.4, t 2.0 |
  | 24 months | +28.6, t 4.55 | +26.4, t 3.48 |
  | after 0.5% round trip / capped +100% | +12.6 / +11.4 | +13.3 / +12.1 |
  | industry-adjusted benchmark | +8.5, t 1.08 | +8.3, t 0.98 |
  | cyclical / non-cyclical part | +17.8 / +7.0 (t 1.25) | +14.6 / +15.2 (t 2.33) |

- **Episode-level incremental value over BASE** (one observation per flag episode; event minus the same-month,
  same-size mean of BASE rows the rule does not flag):

  | | dev: episodes, mean, % > 0, t, median, after 0.5% cost | val |
  |---|---|---|
  | A42 | 92, **+12.6**, 61%, t 3.12, median +8.1, +12.1 | 57, **+10.1**, 56%, t 1.97, median +4.4 |
  | A53 | 93, +14.6, 61%, t 3.68, +7.2, +14.1 | 59, +8.3, 56%, t 1.76 |
  | A49 | 114, +12.3, 62%, t 3.37, +8.1, +11.8 | 81, +6.0, 52%, t 1.43 |

  Episode t-values are naive (episodes overlap in time). The yearly-cohort paired t of 1.75–2.06 is the conservative
  figure.
- **Effect on the recommendation:** the finalists below are unchanged. A42 stays primary, and A53/A49 should not take
  a slot (same events). The third slot is optional. C25 is the only independent signal left: its cleaned data is
  unchanged, but it fails search adjustment and the within-industry test. Leaving the slot empty is also defensible.

## Verdict per candidate
- **A42: survives attacks 2 and 3; fails attack 1 unconditionally (adjusted p 0.32–0.63); passes conditionally on
  BASE (adjusted p 0.017 / < 0.001).** It beats BASE in dev, val and within the same industry. It isn't a cyclical
  tilt. Weak points: about 40 companies; precision about 51% on val; the 24-month val median is negative; the
  industry-adjusted benchmark halves its dev t.
- **C24: fails attack 1 (adjusted p 0.54–0.94).** It passes most of attack 2 (+8.5 over BASE; the industry-matched
  version holds). It is fragile on the window (91 days: nothing), and val is weak (precision 0.50, 24m −7.8).
- **C25: fails attack 1 after conditioning (adjusted p 0.15 unconditional, 0.86 vs BASE cells) and the within-industry
  test (−0.8).** It has the best stability and val at 12 months (+8.8, precision 0.60), but the 24m val is −19 and
  the dev sample is only 19 companies.
- **B53: fails attacks 1, 2 and 3:** adjusted p 0.71–1.0; +3.4 over BASE (t 0.45); within-parent p 0.12;
  non-cyclical part +1.7; second half t 1.24. It is MU and Chinese ADRs. Not a finalist.
- **BASE:** dev +5.3 (company-bootstrap 5th percentile 0.0), val +2.1 with precision 0.46. It is mostly a
  cyclical-hardware effect. Its value here is as the control.

## Recommended finalists (≤ 3) for the sealed non-tech test
Common definitions (each signal month-end m; identical to the tech panel and harness):
- **Eligible:** max daily market cap over the last 252 trading days ≥ $2B; market cap at m ≥ $1B; 63-day mean daily
  dollar volume (close × volume, ≥ 40 days) ≥ $10M; ≥ 365 days of prices. Market cap = split-adjusted close × shares
  outstanding (`history.market_cap_history`).
- **Punished:** excess_decline ≤ −0.25. excess_decline = adj. close(m) / max adj. close over the last 252 trading
  days − 1 − β × (SPY(m) / SPY(on the high date) − 1). β = 2/3 × raw β + 1/3, where raw β comes from weekly (Friday)
  returns vs SPY over the last 104 weeks; if fewer than 52 weeks, β = 1.0.
- **Large:** market cap at m ≥ $10B (this is also the harness "large" bucket).
- **d_dil_1y:** change in split-adjusted basic weighted-average shares, latest fiscal year vs the prior fiscal year,
  SEC company facts as filed by m (`quality.dilution` via `sec.as_of`). The Yahoo annual fallback applies only if the
  latest SEC annual is > 456 days old. Missing (incl. companies with a first periodic report < 4 years before m) =
  not flagged.
- **Outcome/benchmark:** harness: x_12m = 252-trading-day return − SPY; exit rule of the 3.5 protocol; benchmark =
  equal-weight eligible non-tech companies, same month and size bucket. All flagged company-months count.

1. **A42 (primary)** = eligible & punished & large & d_dil_1y ≤ 0.02 & **diluted EPS of the latest quarter < the same
   quarter a year earlier**.
   - Which quarter: the latest fiscal quarter whose *first* reporting filing has `filed` ≤ m, with quarter end ≥
     m − 200 days.
   - Values: the quarterly (80–100-day) value and the same-length value ending 364 ± 15 days earlier, **both from that
     same first filing**.
   - Tags in order: us-gaap EarningsPerShareDiluted → EarningsPerShareBasicAndDiluted → EarningsPerShareBasic →
     ifrs-full DilutedEarningsLossPerShare → BasicAndDilutedEarningsLossPerShare.
   - Q4 = FY (350–380 days, from the 10-K) − 9M YTD (260–285 days, from the Q3 filing), current and prior each from
     one filing, used only when no 3-month value exists within 12 days of that quarter end.
   - Flag if (cur − prior)/|prior| < 0; a prior of 0 or missing = not flagged.
   - Code: `research/3.6/scripts/A_sue.py` (`eps_yoy`).
2. **BASE (control)** = eligible & punished & large & d_dil_1y ≤ 0.02. This is the live Discover gate; the volatility
   and acquisition filters are left out because they add nothing on dev (+0.1). It is needed so the sealed test can
   measure A42's *incremental* value. Pre-register the secondary statistic: A42 event minus the mean of BASE rows not
   flagged by A42, same month and size, yearly t.
3. **C25 (lower confidence)** = eligible & punished & large & insider net buying over 182 days. Source: SEC Insider
   Transactions Data Sets (Form 4 non-derivative table).
   - Who counts: reporting owners whose relationship includes Officer or Director (10%-owner-only excluded).
   - Value = shares × price per share.
   - Timing: a trade counts at m if FILING_DATE ≤ m and TRANS_DATE > m − 182 days.
   - Non-routine purchase: code P where the same owner did NOT also buy code P at the same issuer in the same calendar
     month in each of the 3 prior calendar years. This needs trade history from 3 years before the first signal.
   - Flag if (i) ≥ 1 owner has a non-routine P ≥ $25,000 in the window and (ii) the summed value of those non-routine
     ≥ $25k purchases > the summed value of all officer/director S (sale) transactions in the window, any size.
   - Code: `C_insider_load.py`, `C_features.py` (`nb182`, `usd182`, `usd_s182`). The sealed builder must download
     Form 4 data for the non-tech issuers.
   - If breadth is preferred over the large-cap focus, swap in C24 (the same rule without "large"). Its val precision
     of 0.50 makes the sealed precision > 52% bar unlikely to be met.

Not recommended: B53/B39 (failed all three attacks; also, many non-tech filers lack a gross-profit line) and any
combination (X3 failed val).

## Confidence
Low-to-moderate for A42, low for C25, and BASE is a control. Judged against "nothing", none of the four candidates
is beyond what 219 correlated tries produce by chance (best adjusted p 0.15). The evidence that holds up is
narrower. The punished, non-diluting large-cap family has a real common component (23 rules pass vs ≤ 2 by chance),
but it is mostly cyclical hardware. Within that family, a falling quarterly EPS (A42) is the only refinement that
beats BASE on dev and val, inside the same industry, and in conditional permutations. It rests on about 40 tech
companies, with about 51% precision and a negative 24-month median on val. A sealed non-tech pass for A42, together
with A42 beating BASE there, would be the first evidence not shaped by this search.
