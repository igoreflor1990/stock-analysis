# T4 — Value-trap flags (step 3.4 evidence for the 3.5 study)

Agent T4, 2026-12-20. Protocol: research/3.5_validation_protocol.md. Shared scoring: pipeline/evaluate.py.

## Pre-registered candidates (written before any test was run)

Test set: eligible universe (`evaluate.eligible`), punished names (`excess_decline <= -0.25`), signal months in
development (2012-01..2021-12) to explore, validation (2022-01..2023-12) to confirm. Hold-out (2024+) not read.
Outcome: `x_12m` (12-month return minus SPY), secondary `x_24m`. Left tail = share losing > 30% vs SPY.

"Winners" = top decile of x_12m among punished names in the same period (pooled); a flag "removes" a winner if it flags it.

Flags and the variants to be tried (no others will be added after seeing results):

1. **Capex sustainability** (capex-heavy only: capex ÷ revenue, max of latest 12 months and 3-year average (lags 12/24
   months in the panel), in the top 25% of that month's eligible universe).
   - Q1 Funded line: capex ÷ (OCF − SBC). Green < 0.75, amber 0.75–1.0, red > 1.0 or OCF − SBC ≤ 0 (i.e. FCF − SBC < 0).
   - Proxy for Q2/Q4 (returns/asset growth): capex growth − revenue growth over 12 months. Green < 0, amber 0–20 pp, red > 20 pp.
   - 1a: heavy AND Q1 red. 1b: heavy AND capex growth > revenue growth (amber or red). 1c: heavy AND capex-growth red.
   - 1d (brief's rule): heavy AND (Q1 red OR capex growth > revenue growth). 1e (METHODOLOGY "2 reds"): heavy AND Q1 red AND capex-growth red.
2. **Broken fundamentals:** 2a rev growth < 0 AND operating-margin change < 0; 2b rev growth < −5% AND op-margin change < −2 pp.
3. **Cash burn financed by dilution:** FCF − SBC < 0 AND share count growth 3y/yr > 5% (3a); > 10% (3b).
4. **Leverage:** 4a net debt > 3× OCF, or OCF ≤ 0 with net debt > 0; 4b same with 5×; 4c 4a with leases added to debt.
5. **Receivables stretching:** 5a `i_receivables_gap` in the month's top decile (eligible universe); 5b same, using the
   pre-acquisition-adjustment raw value where the pipeline blanked it; 5c 5a AND gap > 20 pp.
6. **Short history:** 6a dilution source in ('too new', 'SEC quarterly, since listing'); 6b 'too new' only.
7. **Large one-offs:** 7a impairment > 5% of revenue; 7b restructuring > 5% of revenue; 7c either.
8. **Insider buying (bonus, not a flag):** ≥ 1 officer/director non-routine open-market purchase ≥ $25k in prior 182 days
   (8a); ≥ 2 distinct buyers (8b). Signal months 2020-07..2023-12 only (data start 2020): 2020-07..2021-12 is dev,
   2022–2023 is val.

Added candidates (max 3):

9. **Short cash runway** (METHODOLOGY "Distress"): FCF (OCF − capex) < 0 and cash ÷ annual burn < 1.5 years (9a); < 1 year (9b).
10. **Extreme accruals** (earnings quality): (EBIT − OCF) ÷ total assets in the month's top decile (eligible universe).
11. **Fresh revenue break:** latest quarter's year-on-year growth more than 10 pp below the prior 3 quarters' average (`i_q_break < −0.10`).

Decision rule (protocol): adopt only if better on development and not worse on validation; with many variants a
yearly t-stat around 2 is needed to count as evidence. Survivorship: the panel currently holds survivors only
(no `fwd_*_ended` rows), so bankruptcies/delistings — the disasters a trap flag exists to catch — are missing.

---

## Results (run 2026-12-20; 52 variants logged to cache/history/variants_log.jsonl, agent T4)

Scripts: research/3.5/scripts/T4_flags.py (features, flags, scoring, logging; `T4_LOG=1` to log),
T4_table.py (tables), T4_byyear.py (year-by-year diagnostics). Raw numbers: research/3.5/T4_results.json.

Test set: punished eligible names — dev 4,201 stock-months (247 companies, 120 months; 26% of them in 2021),
val 2,697 (255 companies, 24 months). Base: dev mean x_12m +4.3% (monthly average), 28% lose > 30% vs SPY;
val −9.9%, 37% lose > 30%.

**How to read.** Two views:
- *Within-month* (the right view for a ranking flag): each month, flagged minus unflagged punished names, then averaged
  (tail gap = difference in share losing > 30%; median gap; t from yearly averages, dev only — val has 2 years).
- *Pooled*: all flagged vs all unflagged stock-months. Pooled gaps look much larger for several flags (dilution,
  short history, leverage) only because those names cluster in 2021–2022, the worst years. Within-month removes that.

### Within-month gaps, flagged minus unflagged (x_12m; + tail gap = flag catches more losers)

| Flag | dev: % flagged | dev tail gap (t) | dev median gap (t) | dev mean gap (t, yrs worse) | val: % flagged | val tail gap | val median gap | val mean gap | winners removed dev / val (share of top-decile winners vs share flagged) |
|---|---|---|---|---|---|---|---|---|---|
| 1a capex heavy & funded red | 8.9% | +0.7 (0.2) | +7.2 (1.3) | +3.7 (0.7, 4/10) | 11.4% | −0.4 | +12.5 | +9.5 | 11% vs 9% / 21% vs 11% |
| 1b heavy & capex growth > rev growth | 11.5% | −6.1 (−1.3) | +7.1 (1.3) | +3.9 (0.7) | 9.7% | −8.5 | +16.1 | +11.9 | 9% / 13% |
| 1c heavy & capex growth > rev +20pp | 8.7% | −3.4 (−0.7) | +10.8 (1.4) | +6.9 (0.9) | 6.3% | −6.8 | +14.2 | +11.8 | 8% / 9% |
| 1d heavy & (funded red or capex>rev) | 15.7% | **−6.5 (−2.1)** | +9.0 (1.9) | +7.1 (1.3) | 16.6% | −3.7 | +11.7 | +10.3 | 16% / 25% |
| 1e heavy & both red ("2 reds") | 3.5% | +10.2 (1.0) | +3.0 (0.4) | −3.0 (−0.1) | 3.0% | −10.8 | +20.8 | +15.1 | 5% / 6% |
| 2a rev growth < 0 & op-margin down | 15.4% | −1.9 (−0.5) | −1.1 (−0.1) | +0.9 (0.2) | 7.9% | −1.8 | +9.6 | +5.5 | 19% / 10% |
| 2b rev < −5% & op-margin < −2pp | 9.4% | −1.8 (−0.2) | +8.1 (0.7) | +9.3 (0.7) | 4.9% | −1.1 | +12.2 | +4.6 | 12% / 6% |
| 3a FCF−SBC < 0 & dilution > 5%/yr | 10.7% | +8.6 (0.9) | +1.2 (0.3) | −4.2 (−0.3) | 24.2% | +3.7 | −1.6 | +4.8 | 10% / 37% |
| 3b FCF−SBC < 0 & dilution > 10%/yr | 5.4% | +14.4 (1.3) | −5.6 (0.0) | −9.7 (−0.5) | 10.3% | +1.2 | +4.2 | +8.0 | 4% / 18% |
| 4a net debt > 3×OCF, or OCF ≤ 0 & net debt > 0 | 15.1% | −1.4 (−0.3) | +8.4 (0.8) | +8.0 (0.8) | 22.0% | +9.5 | −6.2 | −2.8 | 15% / 21% |
| 4b same, 5×OCF | 9.5% | +3.7 (0.6) | +10.4 (0.6) | +11.4 (0.8) | 16.2% | +9.0 | −4.7 | −0.4 | 11% / 18% |
| 4c 4a incl. leases | 16.8% | −1.0 (−0.3) | +7.6 (0.7) | +7.4 (0.7) | 23.5% | +9.4 | −7.3 | −3.2 | 17% / 23% |
| 5a receivables gap top decile | 8.0% | +2.3 (0.5) | +5.5 (1.1) | +3.3 (0.7) | 9.3% | +13.0 | −9.7 | −9.0 | 11% / 9% |
| 5b 5a incl. acquisition-blanked values | 10.1% | +4.6 (1.1) | +3.9 (0.9) | +0.4 (0.1) | 11.4% | +11.8 | −9.5 | −8.3 | 11% / 10% |
| 5c 5a & gap > 20pp | 7.4% | +0.9 (0.1) | +13.3 (1.9) | +8.6 (1.4) | 9.3% | +13.0 | −9.7 | −9.0 | 11% / 9% |
| 6a short history (too new or < 4y listed) | 16.9% | +17.9 (1.5) | −0.5 (0.8) | −1.8 (0.6) | 28.2% | +12.7 | −14.0 | −7.3 | 23% / 25% |
| 6b too new only (< 4 quarters) | 9.9% | +3.3 (−0.2) | +10.7 (1.4) | +11.7 (1.5) | 13.9% | +2.7 | −0.4 | −1.6 | 17% / 17% |
| 7a impairment > 5% of revenue | 2.7% | +13.9 (0.6) | −1.4 (0.5) | −7.8 (0.2) | 2.5% | +13.5 | +2.5 | +0.8 | 6% / 3% |
| 7b restructuring > 5% of revenue | 0.7% | +9.3 (−0.5) | +3.3 (1.1) | −1.0 (0.8) | 1.0% | +12.8 | +3.1 | −4.4 | 0% / 1% |
| 7c either > 5% | 3.4% | +11.7 (0.4) | +1.6 (0.8) | −4.8 (0.5) | 3.4% | +7.9 | +2.8 | +2.4 | 6% / 4% |
| 9a runway < 1.5 years | 2.1% | +7.1 (0.2) | −8.5 (−1.1) | −13.0 (−1.4) | 2.5% | +1.0 | +15.3 | +11.0 | 2% / 4% |
| 9b runway < 1 year | 1.0% | +7.0 (0.4) | +3.1 (0.1) | −4.5 (−0.3) | 1.0% | −4.3 | +27.1 | +18.2 | 2% / 2% |
| 10 accruals top decile | 11.3% | +4.2 (1.3) | −2.7 (−0.3) | **−6.6 (−0.9, 8/10)** | 7.9% | +4.2 | −6.7 | **−9.3 (2/2)** | 12% / 4% |
| 11 fresh revenue break < −10pp | 16.3% | −2.5 (−1.1) | −0.3 (−0.2) | 0.0 (0.0) | 25.3% | +1.1 | +0.4 | +3.3 | 16% / 27% |

All gaps in percentage points of x_12m (tail gap in points of share). "Winners removed": share of the period's
top-decile x_12m punished names that the flag hits; a good flag hits a smaller share of winners than its overall share.

### Pooled view (key flags, x_12m): flagged vs unflagged median and tail share

| Flag | dev median F / U | dev tail F / U | val median F / U | val tail F / U |
|---|---|---|---|---|
| 3a burn + dilution > 5% | −22.1% / −5.3% | 43.5% / 26.6% | −20.8% / −17.1% | 40.2% / 36.1% |
| 4a leverage | −12.4% / −5.5% | 33.5% / 27.5% | −25.1% / −16.0% | 45.9% / 34.6% |
| 6a short history | −26.1% / −4.7% | 47.3% / 24.6% | −24.8% / −14.6% | 45.3% / 33.9% |
| 7a impairment > 5% | −15.8% / −6.6% | 40.0% / 28.1% | −33.7% / −17.3% | 53.7% / 36.7% |
| 10 accruals top decile | −9.6% / −6.4% | 28.5% / 28.4% | −17.3% / −17.5% | 38.7% / 37.0% |
| 1d capex rule | −1.1% / −8.1% | 23.6% / 29.4% | −9.5% / −18.6% | 34.3% / 37.7% |

The pooled gaps for 3a/4a/6a mostly shrink within-month: these names were concentrated in 2021–22 entries.

### Insider buying (bonus, not a flag) — signal months 2020-07..2023-12 only

Purchase data starts in 2020 (trades read only up to 2023-12-31), so this spans the end of dev (2020-07..2021-12,
18 months, 1,380 punished stock-months) and all of val (24 months, 2,697). No yearly t-stat is meaningful with 3.5 years.

| Variant | period | % with buying | mean gap | median gap | tail gap | 24m mean gap | by year (mean gap) |
|---|---|---|---|---|---|---|---|
| 8a ≥ 1 officer/director buyer, ≥ $25k, 6 mo | dev (2020-07..2021) | 11.1% | +10.1 | +12.5 | −24.5 | +23.2 | 2020 −1.7, 2021 +16.0 |
| | val | 13.7% | +21.5 | +26.5 | −20.1 | +10.9 | 2022 +17.0, 2023 +26.1 |
| 8b ≥ 2 buyers | dev | 2.5% | +22.8 | +25.3 | −27.3 | +44.4 | |
| | val | 4.7% | +25.4 | +33.3 | −20.9 | +26.8 | |

Punished names with insider buying lost > 30% vs SPY about half as often (val 21% vs 40%). Consistent in 3 of 4 years.

## Findings

1. **No candidate flag meets the protocol's bar for exclusion** (better on dev and not worse on val, with yearly t ≈ 2).
2. **Capex sustainability points the wrong way for 2012–2023.** Capex-heavy punished names that were outspending cash
   or growing capex faster than revenue did *better*: rule 1d had a 6.5-point *lower* loser share in dev (t −2.1) and
   3.7 lower in val, with higher medians in both. The "two reds" rule (1e) is tiny (25/17 companies) and flips sign.
   Flagged names are a mix (semiconductors 22%, infrastructure software incl. data-centre operators 17%, application
   software 11%, communication equipment 10%, internet 9%; most frequent VSAT, MU, GDS, SWKS, IPGP, ZS, BIDU). The hyperscaler AI build-out is in the hold-out
   period and cannot be judged here. Published evidence (Titman-Wei-Xie, Cooper-Gulen-Schill) is market-wide.
3. **Broken fundamentals (2a/2b) and fresh revenue break (11) add nothing**: punished names with falling revenue and
   margins did no worse than other punished names. Intact already scores these.
4. **Weak but consistent left-tail signals** (direction the same in dev and val, t < 2):
   - Extreme accruals (10): mean −6.6 pts dev (worse in 8 of 10 years), −9.3 val; loser share +4.2 pts in both;
     removes fewer winners than its share in val (4% vs 8%). Leading candidate for a cap.
   - Short history (6a, listed < 4 years incl. too new): loser share +18 pts dev (t 1.5), +13 val; but it also removes
     winners at about its own rate (23–25%), i.e. recent listings are higher-variance rather than simply worse.
   - Impairment > 5% of revenue (7a): loser share +14 pts in both periods, but only 19/12 companies.
5. **Mixed / fails development**: burn financed by dilution (3a/3b: worse tail in dev, near zero in val; 3a removed 37%
   of val winners), leverage (4a–4c: nothing in dev, worse in val: tail +9.5, median −6), receivables stretching
   (5a–5c: nothing in dev, clearly worse in val: tail +13, median −10), short cash runway (9a/9b: ≤ 14 companies, sign flips).
6. **Insider buying supports the D-047 bonus**, strongly in direction (≈ +10 to +22 pts mean, loser share halved), but
   over only 3.5 years (2020-07..2023), one regime, overlapping windows.

## Recommendations (provisional until delisted companies are in the panel)

| Flag | Recommendation | Confidence |
|---|---|---|
| Capex sustainability | **Label only** (traffic-light panel as agreed); do not exclude or cap. Revisit on hold-out at the end of Phase 3 and with delisted names | Medium (that it shouldn't exclude, for 2012–2023) |
| Broken fundamentals | **Drop** as a flag (already in Intact) | Medium |
| Burn financed by dilution | **Label only** (Dilution already scores it) | Low |
| Leverage | **Label only** now; strongest case for upgrade to cap once delisted/bankrupt names arrive | Low (survivorship hits this flag most) |
| Receivables stretching | **Label only** (val-only signal; fails dev) | Low |
| Short history | **Label only** ("recent listing, wider range of outcomes"); consider a cap if the effect survives delisted data | Low–medium |
| Large one-offs (impairment) | **Label only** (tiny sample) | Low |
| Short cash runway | **Label only** / retest — too few cases among survivors | Very low |
| Extreme accruals | **Label now; leading candidate for a cap** (consistent in both periods, Sloan 1996 anomaly), needs t ≈ 2 | Low–medium |
| Fresh revenue break | **Drop** | Medium |
| Insider buying (bonus) | **Keep as bonus** (D-047); ≥ 2 buyers is stronger; re-check as more years arrive | Medium (direction), low (size) |

## Caveats

- **Survivorship (crucial).** The panel has no stopped-trading rows yet (`fwd_*_ended` empty): every punished name here
  survived to 2026. Bankruptcies and distressed takeovers — exactly what leverage, runway, burn-plus-dilution and
  accrual flags exist to catch — are missing, so these flags look less useful than they are. Treat every "label only"
  as provisional; re-run T4_flags.py once delisted prices are in the panel and state the coverage share.
- **Clustering.** Flagged observations are overlapping monthly windows of few companies (often 15–80 names);
  val has 2 years, so no val t-stat. Pooled numbers mix years and overstate several gaps.
- **Dev is 2021-heavy** (26% of punished stock-months), so dev is partly another 2022 story.
- **Proxies.** Capex Q2/Q4 (return, depreciation) are proxied by capex growth vs revenue growth; RPO (Q3) and leases
  trend were not tested. Accruals use EBIT (impairments added back) − OCF, not net income. Capex lags come from the
  panel's earlier months (point-in-time).
- **Hold-out.** No signal month ≥ 2024 was read; insider trades cut at 2023-12-31. Outcome windows for val signal
  months run into 2024–2025 by construction (evaluate.load).
