# Methodology

Plain-English description of how the screen works. Each section is filled in only once we've agreed it (see DECISIONS.md). Nothing here is final until marked **Agreed**.

## The core question — **Agreed** (2026-12-07)
> Has the stock fallen much further than its peers and the market, while its business, near-term expectations and balance sheet have held up, so that it now looks cheap against peers, the market and its own history? And is there no clear sign that the fall reflects real damage the numbers haven't caught up with yet?

It splits into five tests. Each is measured once, so no fact is counted twice:
1. **Punished:** the price fell more than its baselines (drawdown and returns over rolling windows, not year-to-date).
2. **Intact:** growth, margins, and cash flow net of stock-based pay.
3. **Expectations holding:** the direction and trend of analyst estimate revisions.
4. **Cheap:** valuation against peers, the market and the stock's own history.
5. **Not a trap:** balance sheet, earnings quality, a long-term-risk warning, and value-trap flags.

Sentiment explains *why* the stock fell. It sits outside the score.

The output is a research shortlist to investigate, not buy recommendations. Horizon: 12+ months.

### Design principles that follow from this
- **Measure the price fall once.** Valuation against its own history, analyst target upside and the disconnect all rise automatically when a price falls. Components are built so they add information the price drop doesn't already contain.
- **Flat estimates aren't proof.** Analysts revise slowly, and consensus covers only 1–2 years, while AI-disruption fear is about years 3–10. The method shows what growth the price implies (reverse DCF) and warns where the fear is long-term.

## Three-level baselines: peers, industry, market — **Agreed in principle** (2026-12-07)
Every stock's performance is compared at three levels:
1. **Close peers:** the 2–6 most comparable companies.
2. **Industry:** a broader industry benchmark.
3. **Market:** the S&P 500.

Purpose:
- **Fair comparisons:** "down 30%" means something different when peers are down 28% than when they're up 5%.
- **Attribution:** splitting a move into a market part (macro: inflation, jobs, rates), an industry part (e.g., AI fear across software) and a company-specific part. This shows on each stock's page and goes to the sentiment module, so the narrative can be checked against where the move actually came from.

Note: industry-wide selloffs (e.g., AI-disruption fear across software) are the main target, so the industry part of a decline is **not** removed from the "Punished" score. How the attribution feeds the score is decided at step 1.5.

**How close peers are chosen — Agreed (2026-12-20):**
- Peers are ranked by how similar their **10-K business descriptions** are (the Hoberg & Phillips text-similarity method, computed on fresh EDGAR filings and refreshed yearly when the 10-K is filed).
- **The 5 most similar companies** from the universe plus the watchlist become peers (D-048). Similarity weights distinctive words more (TF-IDF: "lithography" counts more than "customers"), and words used by a quarter or more of companies are ignored. If even the best match is weak (score below 0.10), the stock page says "weak peers". Text comes from the latest annual report's business section; Yahoo's business summary is a labelled fallback for the few reports that can't be read.
- Check (2026-12-20): a stock's top-5 peers share its Yahoo industry about half the time (16% by chance), and their weekly returns move together at 0.45 (random pair 0.22). Examples: Paycom → Paylocity, ADP, Paychex, Bill, Workday; ASML → KLA, Onto, Photronics, Ichor, Qnity.
- Foreign filers use their 20-F business section. Firms without a usable filing (e.g., very recent IPOs) fall back to the same industry label + closest market cap.
- **User overrides** (add or remove peers) live in the config file.
- Each stock page lists its peers with similarity scores. Stocks that "move most like" it are shown as context but are **not** used to pick peers: choosing by co-movement would make the company-specific part of a fall look small by construction.

*Still open:* the industry benchmark for each group (Phase 2). Beta adjustment: agreed (see Punished).

## Two modes
- **Discover:** every stock in the universe is scored daily; names that pass the eligibility gates are ranked by the Opportunity Index.
- **Watchlist:** bookmarked stocks are scored the same way every day, whether or not they pass the gates, with a note on which gates they pass or fail.
- **Bookmark scope — Agreed (2026-12-20):** any stock or ADR listed on a US exchange that files with the SEC. Safeguards for names outside the tech universe:
  - Peers are found among **all SEC filers** by business-description similarity; their data is fetched too.
  - Components or metrics that don't fit the business model (e.g., gross profit and EV for banks; EBIT for REITs; RPO for non-subscription firms) show **"not applicable"**, and their weight moves to the other components. The exact list is set at 3.1.
  - An **"outside tech universe"** badge is shown.
  - Such names **never enter the Discover ranking or the top-10 alerts**.
  - Foreign-listed shares can't be bookmarked (patchy free data, no SEC filings).

## Capex sustainability check — **Agreed** (principle 2026-12-07; measures and rules 2026-12-20)
For companies that invest heavily (selected by capex intensity, not a hand-picked list), five questions test whether the spending is sustainable or has crossed a line:
1. **Funded?** Can internal cash (operating cash flow − stock-based pay) pay for it, without debt and leases rising?
2. **Earning a return?** Incremental return on invested capital, lagged 1–2 years, plus revenue per dollar of plant and equipment.
3. **Backed by demand?** Is contracted future revenue (RPO) growing at least as fast as capex?
4. **Honestly depreciated?** Capex vs depreciation, the implied asset life and its trend, and any disclosed useful-life changes.
5. **Industry-wide overbuild?** Is total capex across the capex-heavy group growing far faster than its revenue?

Why: research finds that sharp capex increases, fast asset growth and industry-wide investment booms tend to be followed by poor returns. Server useful-life choices also move reported profit by billions. Details and sources: research/1.3_value_investing_brief.md §3b.

Proposed use (finalized at 1.5 / 3.4):
- The fairer cash-flow measure (owner earnings) is used only when questions 1–2 are not red; otherwise raw FCF.
- Red on 2+ questions → value-trap flag.
- Traffic-light panel on the stock page.
- The industry overbuild reading is shown once on the dashboard and passed to the sentiment module.

**Agreed details (2026-12-20):**
- **Who:** lights are shown for every company with data. The check *acts* (flag and adjustment switch) on the most capex-intensive **25%** of the universe (D-039) by capex ÷ revenue, using the 3-year average or the latest 12 months, whichever is higher (catches new build-outs). On 2026-12-18 that meant ≥ 5.9% of revenue, 80 names.
- **Measures:**
  1. Funded: capex ÷ (operating cash flow − stock-based pay), latest 12 months and trend; change in net debt including leases.
  2. Return: incremental ROIC (change in after-tax operating profit ÷ change in invested capital, investment lagged 1–3 years) vs a hurdle rate in the config ⚠️ (an assumption, calibrated in Phase 3); asset turnover (revenue ÷ gross plant and equipment) trend.
  3. Demand: RPO growth vs capex growth.
  4. Depreciation: capex ÷ depreciation; implied asset life (gross plant and equipment ÷ depreciation) and its trend; disclosed useful-life changes (from the Phase 4 filing reader).
  5. Industry: total capex growth vs total revenue growth across the capex-heavy group.
- **Missing data** shows grey, never a guessed color; 2+ grey → "insufficient data for capex check" note.
- **Flag rule:** red on 2+ of questions 1–4 → value-trap flag. The owner-earnings adjustment is used only when questions 1 and 2 are not red (otherwise raw FCF). Question 5 is market-level context, shown once and passed to the sentiment module; it doesn't count toward any single company's flag.

Red/amber/green lines are set from real data in Phase 3. Data coverage checked at 2.4: RPO reported by ~54% of 10-K filers (mostly subscription firms); gross PP&E via SEC for 78% of capex-heavy names, rest from Yahoo (D-037). Segment data not yet tested.

## Universe — **Agreed** (2026-12-20), settings in config.toml
- **Industries (Yahoo labels):** core tech (Software—Application, Software—Infrastructure, Semiconductors, Semiconductor Equipment & Materials, IT Services, Communication Equipment, Computer Hardware, Consumer Electronics) + internet platforms (Internet Content & Information, Internet Retail, Electronic Gaming & Multimedia). The platforms are needed because Alphabet, Meta and Amazon sit outside Yahoo's Technology sector. An **always-include** list in the config adds individual names (e.g., hardware supply-chain firms) without bringing in whole industries; an always-exclude list handles data problems.
- **Size:** peak market cap **≥ $2B at any point in the last 12 months** and **≥ $1B today**, so stocks that fell below $2B stay in just when they become interesting.
- **Liquidity:** ≥ $10M average daily dollar volume (3 months). A safeguard; it rarely binds above $1–2B.
- **Listing:** US-exchange-listed only (no OTC). Share classes merged to one line per company (most-traded class).
- **Foreign companies:** included. For foreign private issuers (20-F/40-F filers: no quarterly 10-Q, exempt from Form 4), parts they don't report are skipped, not guessed, and the enough-data gate applies.
- **Size on 2026-12-20 (probe):** ~273 US-HQ / ~358 including foreign-HQ companies. Details: research/2.2_universe_source_brief.md.

## Framework structure — **Agreed** (2026-12-07)
```
UNIVERSE (US tech above a size floor + bookmarks)
  → 1. Entry gates (Discover only; bookmarks skip them but show which they fail)
  → 2. Opportunity Index 0–100 (six components, adjustable weights)
  → 3. Value-trap flags (cap or exclude)
  → 4. Context beside the index, never changing the score:
       Stabilization score · sentiment verdict · market/industry/company breakdown
       · capex panel · reverse-DCF long-term-risk warning
```

## Eligibility gates
Agreed gates (cutoffs calibrated at step 2.5, D-038/D-039):
- **Size and liquidity floor** (Phase 2).
- **Enough data — Agreed (D-039):** all six index components must be computable, and the newest financial figures at most ~15 months old (Yahoo quarterly figures count for foreign annual filers). Recent listings without 4 years of share counts (e.g., CoreWeave, Figma in Dec 2026) wait until their data is complete; they can be bookmarked meanwhile. On 2026-12-18: 295 of 339 pass.
- **Punished — Agreed (D-038):** trails the beta-adjusted S&P 500 by ≥ 25% since its 12-month high.

## Opportunity Index (0–100)
Built from numbers only, with a visible breakdown by component and weights you can adjust.

### Components — structure **Agreed**; metrics decided one at a time
| Component | Test | Candidate metrics (to finalize) |
|---|---|---|
| **Punished** | Fell more than peers, industry, market? | Drawdown from peak; 3/6/12-month returns vs the three baselines. Also an entry gate; small weight in the index |
| **Expectations** | Are analysts' numbers holding? | Direction and trend of EPS and revenue estimate revisions; direction of rating and target changes (analyst conviction folded in here, not a separate component) |
| **Intact** | Has the business worsened? | Change in revenue growth, margin change, owner-earnings trend |
| **Cheap** | Cheap vs peers, market, own history? | EV/EBIT, (FCF − SBC) yield, forward P/E; EV/gross profit for unprofitable firms |
| **Quality** | Good, steady business? | Gross profit ÷ operating assets + 5-year gross-margin stability |
| **Dilution** | Is the holders' share of the company shrinking? | Change in split-adjusted basic share count, per year over 3 years |

#### Punished — partly agreed (2026-12-20)
- **Baseline — Agreed:** the gate and the score compare the stock with the **market** (S&P 500). Industry and peer comparisons appear in the market/industry/company breakdown but don't drive the score. An industry or peer baseline would hide industry-wide sell-offs, which are the main target.
- **Beta adjustment — Agreed:** expected move = beta × market move. Beta comes from 2 years of weekly returns and is pulled partway toward 1.0 to reduce estimation noise. The unadjusted figure is also shown. It can be switched off in the config.
- **Beta formula — Agreed (D-043):** Blume: ⅔ × measured beta + ⅓ × 1.0. A config switch selects Vasicek (shrink toward the industry average) for comparison in the Phase 3 study. Stocks with under 52 weeks of data use their industry's average adjusted beta, with a "short history" note.
- **Worked example (2026-12-18):** Adobe's 12-month high was $357.53 on 2025-12-22; it closed at $205.09 (−42.6%). The S&P 500 (SPY) rose 7.4% over the same dates; beta 1.00, so the expected move was +7.4%. Excess decline = −50.1%, which passes the −25% gate.
- **Edge cases:** the 12-month window rolls, so when an old high drops out the reference high resets and the measured fall can jump (the stock page shows the peak date). Splits and dividends are handled by adjusted prices.
- **Price measure — Provisional default:** **excess decline since the 12-month high.** That is the stock's return from its highest close in the last 12 months to today, minus the beta-adjusted market return over the same dates. The 3/6/12-month returns are shown on the stock page as context. To be tested in the Phase 3 validation study against a 3/6/12-month blend and a 52-week-high variant. Stocks with less than 12 months of history use what's available, with a "short history" note.
- **Gate cutoff — Agreed (2026-12-20, D-038):** the stock must trail the beta-adjusted market by **at least 25%** since its 12-month high. On 2026-12-18, 183 of 339 passed during a broad tech sell-off; fewer pass in calm markets.
- **Round-trips — Agreed:** stocks far below their 12-month high that still beat the market over 12 months (e.g., semiconductor names after a June 2026 peak) stay in, with a "round-trip: still +X% over 12 months" label. The Phase 3 study tests whether they recover differently.

#### Expectations — Agreed (2026-12-20), weights inside the component set at 3.3
Four parts:
1. **EPS revision size:** change in next-12-months consensus EPS, measured against the share price (so EPS near zero or negative doesn't distort it).
2. **Revision breadth:** (analysts revising up − analysts revising down) ÷ total analysts.
3. **Latest earnings surprise:** actual vs consensus.
4. **Revenue revisions:** from our own daily snapshots once they exist (no free revenue-estimate history).

**Rating changes — revised (D-045, 2026-12-20): not scored; shown as context.** The stock page lists recent rating changes (firm, old → new rating, price target). Target-price changes were already display-only.
Why: a test of 9,934 upgrades and downgrades on universe stocks since 2012 found no difference in the next 6–12 months' market-relative returns between upgrades and downgrades, and no broker reliably better than others (differences between firms matched what luck alone produces, including out of sample). The original plan (net rating changes weighted by a broker scorecard with shrinkage, D-019/D-020) is kept as a candidate for the Phase 3 study, which re-tests it with delisted-company data and can bring it back.

**Formulas — Agreed (D-044):**
- *Revision size:* next-12-months consensus EPS (this and next fiscal year blended by the share of this year remaining) now minus 90 days ago, ÷ the share price 90 days ago (not today's price, so a crash doesn't inflate it).
- *Breadth:* (analysts raising − analysts cutting over 30 days) ÷ analysts, averaged over this and next fiscal year.
- *Surprise:* (actual − estimated EPS) ÷ price, latest quarter reported within 200 days.
- *Fiscal-year glitch:* right after a year-end Yahoo can mislabel which year is "this year"; revision size is then skipped (breadth and surprise still count) until the figures line up, with a note on the stock page.
- *Worked example:* Salesforce, 2026-12-18: price −43% from its high, yet NTM EPS rose from $16.10 to $16.25 (+0.06% of price), breadth +0.51 (41 raises, 0 cuts on this year), and Q3 beat by $0.69 (+0.36% of price).

**Window:** starts with Yahoo's ~90-day estimate history. Once our own snapshots cover it, revisions are measured **since the stock's 12-month high**, the same window as Punished. That is the original "disconnect" idea: price change vs estimate change over the same period.
**Thin coverage:** with fewer than 3 analysts, Expectations is left out for that stock, its weight is spread over the other components, and a "thin coverage" badge is shown.
Can't be tested in the Phase 3 historical study (no free history of estimates); it rests on the research until our own data builds up. Field availability ⚠️ to confirm at 2.4.

#### Intact — Agreed (2026-12-20)
Measures **change** (has the business worsened?), scored against the **company's own past**. Peer comparison is shown on the stock page but not scored, so industry-wide damage (e.g., AI hitting all of software) still registers.
- **Core:** change in revenue growth; change in gross and operating margin (percentage points, so loss-makers work too); change in owner-earnings margin (capex adjustment only when the D-010 capex check allows it).
- **Early warnings:** billings growth (revenue + change in deferred revenue); RPO growth; receivables growing faster than sales. Missing fields are skipped, not guessed.
- **Periods:** at least trailing-12-months vs the prior 12 months, plus the latest quarter vs the same quarter last year (against its recent trend) to catch fresh breaks. Quarter-vs-previous-quarter isn't used (seasonality).
- **Forward-looking part — Agreed:**
  - **Contracted revenue (scored, revised D-047):** total RPO growth − revenue growth, counted once (it is also the early-warning RPO measure). The 12-month share isn't available for most companies (tagged by 9; readable from text for 60 of 151), and total RPO coverage isn't comparable across contract lengths, so coverage (RPO ÷ revenue) and the 12-month share (where the filing states it) are shown on the stock page, not scored. Skipped where RPO isn't reported.
  - **Insider buying (scored, small weight, bonus only — D-047):** number of distinct officers and directors who made non-routine open-market purchases of at least $25k in the last 6 months, from SEC Form 4 data. Routine = the same person bought in the same month in each of the prior 3 years. Funds that are only 10% holders are excluded; sales are ignored; no buying is neutral. A quick test (2020–2025) found stocks beat the median universe stock by ~3.5% over the next 12 months after such buying; it reflects management confidence rather than business performance. Used for any company whose insiders file Form 4.
  - **Management guidance trend (staged):** raised / held / cut, extracted from 8-K earnings releases in Phase 4. Displayed first; scored only after extraction accuracy is verified.
  - Not used: analysts' expected growth path (same analysts as Expectations).
- **Formulas — Agreed (3.1):** all in percentage points, latest 12 months vs the 12 months before: revenue-growth change; gross-margin change; operating-margin change (impairments added back); owner-earnings-margin change ((operating cash flow − stock pay − capex) ÷ revenue, or depreciation in place of capex where the capex check allows). Fresh break = latest quarter's year-on-year growth − average of the 3 quarters before. Warnings: billings growth − revenue growth (billings = revenue + change in deferred revenue); RPO growth − revenue growth; receivables growth − revenue growth.
- **Edge cases — Agreed (D-046):** *acquisitions*: when goodwill rises > 10% of prior assets or cash acquisitions exceed 10% of prior revenue, growth-based measures are left out for 4 quarters and the stock is labelled "acquisition-distorted" (margins and cash still count). *One-off charges*: impairments are added back; restructuring is not (recurring cash cost in tech).
- **Worked example (Salesforce, 12 months to Oct 2026):** revenue growth 12.4% vs 8.4% a year earlier (+4.0 pp), but acquisitions equalled 36% of prior revenue, so the growth measures are left out and the label shows; operating margin 20.3% (−0.2 pp); FCF after stock pay 23.4% of revenue (−0.6 pp). Contrast Oracle: growth +16 pp, but FCF after stock pay fell to −62% of revenue (−32 pp) with capex at 121% of revenue.
- Total RPO is used (not the 12-month portion, which only 9 companies tag).

#### Cheap — Agreed (2026-12-20)
- **Measures (blend of three, expressed as yields so negative or near-zero earnings rank last instead of blowing up):** EBIT/EV (trailing 12 months); (FCF − SBC)/EV; forward earnings yield (1 ÷ forward P/E). (Resolved in D-049: forward yield is adjusted for stock pay.) Consensus forward EPS usually excludes stock-based pay; the size of that distortion is measured at 3.1, with a fix if it matters.
- **Compared with:** 50% rank across the whole universe + 50% rank vs close peers and industry. On a given day, ranking across the universe is equivalent to comparing with the market, because the market multiple is the same for every stock. The discount or premium to the S&P 500 is shown on the stock page.
- **Own-history valuation:** shown as a band on the stock page, **not scored** (it rises automatically when the price falls, which Punished already counts).
- **Companies with negative EBIT:** growth-adjusted EV / gross profit, i.e. compared with what firms growing at a similar pace trade at (a simple statistical fit across the universe). How these scores are put on the same scale as the profitable firms' scores is settled at 3.2.
- **Formulas — Agreed (D-049):**
  - *Enterprise value* = market cap + total debt − cash and short-term investments, from the latest SEC balance sheet. Operating leases are left out (operating profit already bears their cost). Where SEC tags clearly miss debt (gap over 5% of market cap), Yahoo's total debt minus leases is used, labelled.
  - *EBIT/EV*: operating profit over 12 months with impairments added back (as in Intact).
  - *(FCF − SBC)/EV*: operating cash flow − capex − stock-based pay.
  - *Forward yield*: next-12-months consensus EPS ÷ price, minus after-tax stock-based pay (21% tax) ÷ market cap, because consensus EPS leaves stock pay out (median 17% of forward earnings). Foreign EPS converted at the latest exchange rate.
  - *Vs peers and industry*: each yield minus the median of the 5 peers and minus the industry median (excluding the stock), averaged, then ranked across the universe.
  - *Unprofitable fallback*: EV/gross profit vs the universe-wide fit of EV/gross profit on revenue growth (6.7× at 0% growth, 10.5× at 30%; growth explains only ~11% of the spread, so it's a rough guide).
- **Worked example (Adobe, 2026-12-18):** EV $78.9B; EBIT/EV 11.7%, (FCF − SBC)/EV 10.8%, adjusted forward yield 10.1%: 91st–97th percentile of the universe, 3.6–9.3 points above peers and industry.
- Backtestable in the Phase 3 study, including whether the forward measure adds value.

#### Quality — Agreed (2026-12-20)
- **Main:** gross profit ÷ operating assets (total assets − cash and investments), so large cash piles don't make tech firms look less profitable. This departs slightly from Novy-Marx's plain gross profit ÷ total assets; the Phase 3 study tests both.
- **Small part:** stability of gross margin over 5 years (the "safe" part of quality). Intact measures margin *change*; this measures *steadiness*.
- ROIC is shown on the stock page, not scored (distorted by R&D expensing).
- **Formulas — Agreed (D-050):** operating assets = total assets − cash, short-term and long-term investments; goodwill stays in (what a company paid for acquisitions is capital it put to work). Steadiness = standard deviation of annual gross margin over the latest 3–5 years (below 3 years Quality uses the main measure alone). Yahoo fills gross profit where SEC lacks it, labelled. Example: Adobe 0.95 (gross profit $23.2B ÷ operating assets $24.3B), margin varied 0.7 points over 5 years.

#### Dilution — Agreed (2026-12-20)
- Change in **split-adjusted basic** shares outstanding, per year over 3 years; the 1-year figure is shown. This captures stock-based pay net of buybacks, and share-funded acquisitions.
- Basic, not diluted, shares: the diluted count moves with the share price under an accounting rule (the treasury-stock method), so it would shift just because the price fell.
- Net payout yield is not used: buybacks that only offset stock pay would look generous, and it overlaps with Cheap.
- **Edge cases — Agreed (D-050):** splits are adjusted, but spin-offs that Yahoo logs as "splits" are not. Companies listed in the last 4 years (IPOs, spin-offs) are measured from their first full quarter after listing, annualized, because pre-IPO share counts leave out preferred stock that converts at the IPO. With fewer than 4 quarters since listing the score is neutral (median) and labelled "too new to measure". Where SEC share data is stale, Yahoo's annual share counts are used, labelled. The latest quarter vs a year earlier is shown for freshness (e.g., Salesforce −14% after its 2026 buyback, while the 3-year rate is −1.4%/yr).

The "disconnect" is not a separate component. It comes from Punished scored together with Expectations, so the price fall isn't counted twice.

Illustrative weights (not defaults; decided at 3.3): Punished 10, Expectations 25, Intact 20, Cheap 25, Quality 10, Dilution 10. (Quality & dilution split into two components on 2026-12-20, D-024.)

### What the history test found so far (round 1, 2026-12-21; D-053)
Tested 2012–2021, confirmed on 2022–2023; companies that stopped trading are still being added, so these results are provisional and flatter weak names.
- **Being punished is not by itself a buying signal.** Punished tech stocks trailed other large tech stocks over the next year, and deeper falls did worse. Punished therefore only decides which stocks are candidates (the −25% gate); it carries no weight in the score.
- **What helped pick among punished stocks:** low share dilution was the most consistent signal (and the best guard against further big losses); officers and directors buying shares was strongly positive in 2020–2023. Quality was mildly positive; Cheap and Intact showed no reliable effect on their own.
- **Chart signals** (momentum, moving averages, RSI, Stabilization labels) did not predict 12-month results; they stay a separate, descriptive timing score. Very volatile punished stocks had far more big further losses.
- **Default weights:** Expectations, Intact, Cheap, Quality, Dilution 20% each (equal weights: the honest choice while differences are this noisy). Value-trap rules are labels until the full test with delisted companies.

### Final history check (2026-12-21; D-055 to D-057)
With 331 companies that stopped trading added, the screen did not beat the tech universe overall; punished small and mid-size tech stocks did worse than the rest. Among companies worth $10B or more the picture was better (2012–2023: the top punished names beat other large caps by about 5 points a year), so Discover now ranks only companies worth $10B or more (top 10). On the untouched 2024–2025 check those picks beat other large caps by 6.4 points on average, but in only 11 of 23 monthly groups, which misses the bar set in advance. **Plainly: a research shortlist with no consistent proven edge.** From the first live run, each day's top 10 is recorded and compared with large-cap tech, which is the real test.

### How metric choices are validated — **Agreed** (2026-12-20)
Metric choices made in Phase 1 are **provisional defaults** based on published research. Step 3.5 becomes a full **validation study**, an *event study*:
- Find every past moment a stock entered "punished" territory.
- Record what each candidate metric said at that moment, using only data public on that date.
- Check which metrics came before better 12-month market-beating recoveries.

Rules:
- The candidate list for each metric is fixed **before** testing.
- Develop on an earlier period, confirm on a later one it wasn't chosen on.
- The study can overturn any default.
- Full protocol: research/3.5_validation_protocol.md (periods: develop on 2012–2021, confirm on 2022–2023, hold out 2024–2025 for one final check; outcome = 12-month return vs the S&P 500; point-in-time SEC data and month-by-month universe).
- Guard against over-tuning (D-051): the most recent period is held out and touched only for final confirmation; parameters are chosen by walk-forward tests (fit on the past, test on the next period); each question tries a small, pre-listed set of variants; every variant tried is logged, so a result can be judged against how many were tried.

Stated limits:
- **Survivorship bias:** Yahoo omits delisted companies, which would make recovery look more common. Addressed with Tiingo's free delisted-company prices (D-041); one paid month ($30) may be bought at 3.5 if the free limits make the study too slow.
- **Few independent sell-off episodes.**
- **Expectations can't be tested historically:** no free source has past consensus estimates. Only our own snapshots exist, from the first run onward.

### Normalization and scoring
*Open: step 3.2.*

### Default weights
*Open: step 3.3.*

## Technical signals — **Agreed** (2026-12-07)
Technical signals stay **outside** the Opportunity Index. They appear as:
- A separate **Stabilization score (0–100)** beside the index, answering "has the selling stopped?". **Inputs — Agreed (2026-12-20):** moving-average distance (21-day ÷ 200-day average); 50-day slope flattening (small weight); strength vs industry over 1–3 months; volatility easing from its peak. Company-specific 12-1 momentum is not used (for sold-off stocks it mostly repeats the size of the fall).
- A **falling-knife flag** that caps the index: price trend still sharply down **and** estimate revisions turning down and/or a recent negative earnings surprise.
- A plain label on each stock, defined by **explicit rules — Agreed (2026-12-20)**; each label shows the rule it met. Cutoffs set from data at 2.5:
  - *Still falling:* a new 1-month low within the last ~2 weeks, or the 50-day average still sloping down steeply.
  - *Basing:* no new low for several weeks and the 50-day average flattening.
  - *Recovering:* price above a rising 50-day average and clearly above its recent low.
  - *Mixed:* meets none of the above; shown with the reading that blocked each label.
  - **Thresholds — Agreed (D-040, "Balanced"; in config.toml):** new 1-month low within 10 trading days, or 50-day average falling > 5% over a month → Still falling. Above a rising 50-day average and ≥ 10% above the 3-month low → Recovering. ≥ 15 trading days since the 3-month low and 50-day average within ±2% over a month → Basing. Rules are checked in that order.
  - The Phase 3 study tests whether "Basing" and "Recovering" names actually recovered better than "Still falling" ones.
- Display only (on the chart): 50/200-day averages, 1-month return, abnormal-volume markers.
- Not used: RSI, chart patterns, accumulation/distribution.

Why: recent losers tend to keep underperforming for 3–12 months, which works against the screen. That persistence is mostly driven by earnings news, and our Expectations test already filters on it. Inside the index, momentum would mostly cancel the "Punished" test. Most chart-based signals have weak evidence once corrected for over-testing. Timing can still be added to the ranking later with a weight slider. Details and sources: research/1.4_technical_analysis_brief.md.

## Value-trap flags
Agreed candidate flags. Rules, and whether each caps the index or excludes the name, are decided at step 3.4:
- **Distress:** high leverage, or a short cash runway for loss-making firms.
- **Capex sustainability:** red on 2+ of questions 1–4 (capex-heavy firms only; see the capex check).
- **Falling knife:** price still falling sharply and estimates turning down.
- **Earnings quality:** low Piotroski F-score, high Beneish M-score, or extreme accruals.

## Sentiment (separate from the index)
Explains why each top-ranked stock fell, citing sources, and checks the story against the numbers. It never changes the score. *Details open: Phase 4.*

## Data sources
*Open: Phase 2.*

## Data sources — **Agreed so far** (step 2.3)
- **SEC EDGAR** (D-033): financial statements, filing dates, Form 4 insider trades, 10-K business text. Free, official, reusable. Requests carry a declared contact (D-031) and stay under 10/second.
- **Yahoo Finance via yfinance** (D-032): prices, market cap and EV, consensus estimates and their 7/30/60/90-day history, analyst rating changes and price targets. The public site shows our own scores, ranks and SEC figures, not Yahoo's raw tables. Data code is written so the source can be swapped.
- **Foreign annual-report filers** (D-034): SEC annual figures plus Yahoo quarterly figures, converted to USD, with a visible "foreign filer" label. Insider buying is skipped (no Form 4). A name drops out if its newest figures are more than 15 months old.
- **Benchmarks** (D-035): market = S&P 500 via SPY (dividend-adjusted). Industry = our own equal-weight average of universe stocks in the same industry, excluding the stock itself; industries with fewer than 8 stocks merge into a neighbour (Consumer Electronics → Computer Hardware; Gaming → Internet Content). The matching index fund (IGV software, SOXX semis, FDN internet) is shown beside it for reference. The historical study uses fund prices, because our averages are built from today's stocks (survivorship bias).
- **Backup prices** (D-036): free Tiingo account cross-checks about 40 stocks a day against Yahoo; Tiingo Power ($30/month) is the switch if Yahoo blocks access. Tiingo data is personal-use only, so it is never shown on the public site.
- **Missing SEC figures** (D-037): SEC first; where SEC data lacks a figure (e.g., gross profit for companies without a gross-profit line, gross PP&E, total debt), Yahoo's figure is used and labelled "from Yahoo" on the stock page. Agreement between the two sources is checked at 3.1.
- **Paid data** (D-041): none for now. Per-analyst data (FMP × TipRanks) not used. (Broker grading itself was later dropped from the score, D-045.)

## Live tracking (D-060)
No rule has shown an edge we can trust in history: the Discover screen missed its pre-set bar on 2024–25 (D-057), and the best rule from the tournament failed on non-tech companies (D-059). Both clean historical tests are used, so the honest next source of evidence is the future.

Every month-end, the pipeline records which companies each of six rules picks, using only what was known that day, and saves the list before any returns exist. As months pass, each rule's picks are compared with the average large tech company (≥ $10B) over 1, 3, 6, 12 and 24 months.

| Rule | Picks |
|---|---|
| Discover top 10 | What the dashboard shows (D-056) |
| Punished large | Every ≥ $10B company down 25%+ vs the market, beta-adjusted (the control) |
| Earnings dip | Punished large, not diluting, latest quarter's EPS below a year earlier |
| Shrinking shares | Punished large with fewer shares than a year ago |
| Estimates holding | Punished large where analysts' next-year EPS estimate hasn't fallen in 90 days |
| Insider buying | Punished large where an officer or director bought ≥ $25k in 6 months |

A rule earns "high confidence" only after at least 24 monthly cohorts have run a full 12 months and it is ahead by at least 3 points a year on average, with a t-statistic of 2 or more (Newey-West, which allows for overlapping months), ahead in at least 60% of cohorts, and not reversing at 24 months. Earlier readings are shown but decide nothing. The earliest verdict is late 2029.
