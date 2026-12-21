# Decisions log

One entry per decision. Newest at the bottom. Entries marked "Settled in brief" came with the original project brief (CLAUDE.md, `<decided_already>`) and are reopened only if the data makes one unworkable.

---

## D-001 · Universe: broad US tech
- **Date:** 2026-12-07
- **Decision:** Screen broad US tech above a market-cap floor (200+ names), not a narrow index.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** Broad universe. Exact industries, floor and ADR treatment are still open (step 2.2).
- **Rationale:** A narrow index would miss mid-caps, where sentiment mispricing is often larger.
- **Sources:** Project brief.

## D-002 · Horizon: 12+ months
- **Date:** 2026-12-07
- **Decision:** Signals are judged for a 12+ month holding horizon.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** 12+ months.
- **Rationale:** Matches the goal of finding sentiment-driven mispricing that takes time to correct.
- **Sources:** Project brief.

## D-003 · Data: free first
- **Date:** 2026-12-07
- **Decision:** Use free sources first; consider a low-cost paid source only if free data fails a real requirement.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** Free first. The paid-source question is decided at step 2.6.
- **Rationale:** Keeps running cost near zero.
- **Sources:** Project brief.

## D-004 · Hosting: GitHub Actions + GitHub Pages
- **Date:** 2026-12-07
- **Decision:** Run daily after US market close on GitHub Actions; publish on GitHub Pages.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** GitHub Actions + Pages. Repo visibility is still open (step 2.1).
- **Rationale:** Free, no server to maintain, history kept in git.
- **Sources:** Project brief.

## D-005 · Alerts: email on new top-10 entrant
- **Date:** 2026-12-07
- **Decision:** Email when a ticker enters the top 10 that wasn't there in the previous run; also on run failure or >20% stale tickers.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** As stated. The email provider is decided at step 5.2.
- **Rationale:** Surfaces new candidates without daily checking.
- **Sources:** Project brief.

## D-006 · One numbers-only Opportunity Index (0–100)
- **Date:** 2026-12-07
- **Decision:** A single 0–100 index built from numbers only, with a visible component breakdown and adjustable weights. Sentiment is a separate section that explains, not scores.
- **Options considered:** Not discussed (settled in brief).
- **Choice:** As stated. Components, metrics and weights are open (steps 1.5, 3.1–3.3).
- **Rationale:** Keeps the score reproducible and auditable; the AI narrative can't move the ranking.
- **Sources:** Project brief.

## D-007 · Two modes: Discover + Watchlist
- **Date:** 2026-12-07
- **Decision:** Besides the screen, the user can bookmark any stock and track it daily even if it fails the criteria.
- **Options considered:** (a) Screen only, as in the original brief; (b) screen plus a user watchlist.
- **Choice:** (b) Discover section (proactive screen) + Watchlist section (bookmarked names, always tracked, with a "qualifies / doesn't qualify because…" note).
- **Rationale:** Covers names the user already has a view on; seeing why a familiar stock does or doesn't qualify is a useful check on the method.
- **Follow-ups:** Bookmark scope (any stock vs US tech only) at 1.5; how bookmarks are added at Phase 5; sentiment for watchlist names at 4.2; watchlist alerts at 5.2.
- **Sources:** User request, 2026-12-07.

## D-008 · Core question reframed into five tests
- **Date:** 2026-12-07
- **Decision:** Adopt the reframed core question (see METHODOLOGY.md) with five tests: Punished, Intact, Expectations holding, Cheap, Not a trap.
- **Options considered:** (a) Original framing: YTD decline, near 52-week low, fundamentals, disconnect, valuation, analysts; (b) reframed five tests, each measured once.
- **Choice:** (b).
- **Rationale:** Under (a), about 75% of the draft index rises automatically when price falls (price, valuation against its own history, analyst target upside, disconnect), which double-counts one fact. YTD resets every January. "Near the 52-week low" repeats the drawdown measure and favors falling knives. Flat 1–2 year estimates can't rule out long-term AI-disruption risk. Quality, balance sheet and dilution were missing.
- **Sources:** Step 1.2 discussion. Supporting evidence comes in the 1.3/1.4 research briefs.

## D-009 · Three-level baselines and move attribution
- **Date:** 2026-12-07
- **Decision:** Compare each stock against close peers (2–6 names), its industry and the market, and split its price move into market, industry and company-specific parts.
- **Options considered:** (a) Market-only comparison; (b) peers + industry + market, with attribution.
- **Choice:** (b). User proposal.
- **Rationale:** Multiple baselines make "punished" fair, and attribution shows whether a move is macro, industry or company-specific. It also gives the sentiment module a numeric check on its narrative. The industry part is not removed from the Punished score, because industry-wide AI-fear selloffs are the main target.
- **Open:** peer selection method, industry benchmarks, beta adjustment (steps 1.5 / Phase 2).
- **Sources:** User request, 2026-12-07.

## D-010 · Capex sustainability check (five questions)
- **Date:** 2026-12-07
- **Decision:** For capex-heavy firms, assess whether spending is sustainable with five questions: funded, earning a return, backed by demand, honestly depreciated, industry-wide overbuild.
- **Options considered:** (a) Always use raw FCF; (b) always adjust FCF for growth capex (owner earnings); (c) a five-question diagnostic, with the capex adjustment applied only when the spending is funded and earning a return.
- **Choice:** (c), agreed in principle. Exact metrics, thresholds and scoring links are finalized at 1.5 / 3.4.
- **Rationale:** (a) penalizes productive build-outs; (b) forgives over-investment, which research links to poor returns. (c) gives the benefit of the doubt only when there's evidence for it, and makes the risk visible.
- **Sources:** Titman, Wei & Xie (2004) JFQA; Cooper, Gulen & Schill (2008) JF; Hoberg & Phillips (2010) JF; Greenwood & Hanson (2015) QJE; Alphabet FY2023 10-K (useful-life change). Full list: research/1.3_value_investing_brief.md §3b.

## D-011 · Technical signals: separate Stabilization score + falling-knife flag
- **Date:** 2026-12-07
- **Decision:** How technical signals enter the screen.
- **Options considered:** (A) inside the Opportunity Index at 10–15%; (B) separate 0–100 Stabilization score beside the index, plus a falling-knife flag that caps the index; (C) flags only.
- **Choice:** (B).
- **Rationale:** Inside the index, momentum largely cancels "Punished" and rewards names already bouncing. Price momentum is mostly earnings momentum (already covered by the Expectations test). Most chart rules have weak evidence after data-snooping correction. B keeps "is it mispriced?" separate from "has the selling stopped?" and stays reversible via a weight slider.
- **Sources:** Novy-Marx (2015) NBER WP 20984; Daniel & Moskowitz (2016) JFE; Avramov, Kaplanski & Subrahmanyam (2021) RFE; Sullivan, Timmermann & White (1999) JF; Jegadeesh & Titman (1993) JF; De Bondt & Thaler (1985) JF. Full list: research/1.4_technical_analysis_brief.md.

## D-012 · Framework structure: gates → five components → flags → context
- **Date:** 2026-12-07
- **Decision:** Overall structure of the framework.
- **Options considered:** (a) Original draft: five weighted components (valuation, fundamentals, disconnect 25% each; analysts 15%; price 10%); (b) four layers: entry gates → five components (Punished, Expectations, Intact, Cheap, Quality & dilution) → value-trap flags → context beside the index; (b) with changes.
- **Choice:** (b).
- **Rationale:** Maps the five tests from D-008 onto separate layers. The disconnect is no longer a standalone component, because that would count the price fall twice. Quality and dilution are added (missing from the draft; strong evidence). Timing and sentiment stay beside the index (D-011, D-006).
- **Sources:** research/1.3 and 1.4 briefs.

## D-013 · "Punished" = entry gate + small index weight
- **Date:** 2026-12-07
- **Decision:** How the size of the price fall enters.
- **Options considered:** (a) gate + ~10% component; (b) gate only; (c) component only at 15–20%, no gate.
- **Choice:** (a).
- **Rationale:** Being sold off is the reason a name is on the list, so it gates eligibility. The ranking then mainly rewards why the fall looks wrong, not just the biggest fallers, while still separating a 40% drop from a 15% one.
- **Sources:** Step 1.5 discussion; D-008 double-counting analysis.

## D-014 · Analyst conviction folded into Expectations
- **Date:** 2026-12-07
- **Decision:** Whether analyst ratings and targets get their own component.
- **Options considered:** (a) fold into Expectations (direction of rating and target changes only); (b) separate 10–15% component (ratings mix, target upside, changes).
- **Choice:** (a).
- **Rationale:** Same analysts as the estimates; ratings skew heavily toward Buy; target upside rises automatically when the price falls. Only the direction of changes adds new information.
- **Sources:** Step 1.2 point 9; step 1.5 discussion.

## D-015 · Punished baseline: market for gate and score
- **Date:** 2026-12-20
- **Decision:** Which baseline the Punished gate and score compare against.
- **Options considered:** (a) market for gate/score, with industry and peers shown in the breakdown; (b) blend 50% market / 25% industry / 25% peers; (c) industry or peers only.
- **Choice:** (a).
- **Rationale:** Industry- or peer-relative baselines net out industry-wide sell-offs (e.g., AI fear across software), which are the main target. The blend tilts toward company-specific drops, which are more often real fundamental problems.
- **Sources:** Step 1.5 discussion; D-009.

## D-016 · Punished: beta-adjusted, beta pulled toward 1.0
- **Date:** 2026-12-20
- **Decision:** Whether the market comparison adjusts for each stock's market sensitivity.
- **Options considered:** (a) beta-adjusted, with beta from 2 years of weekly returns pulled partway toward 1.0; (b) no adjustment.
- **Choice:** (a). The unadjusted figure is shown too; it can be switched off in the config.
- **Rationale:** Fairer to high-beta tech names. Pulling beta toward 1.0 is the standard fix for noisy estimates, because extreme betas drift back toward average.
- **Sources:** Blume (1975), "Betas and Their Regression Tendencies," Journal of Finance ◦ (not re-checked this session).

## D-017 · Provisional defaults now; historical validation study in Phase 3
- **Date:** 2026-12-20
- **Decision:** How to choose metrics given the user's wish to test which ones actually predict recovery.
- **Options considered:** (a) evidence-based provisional defaults in 1.5, validated by an expanded event study in step 3.5 that can overturn any default; (b) leave choices open until a backtest; (c) research only, with a light check.
- **Choice:** (a). First application: Punished price measure = excess decline since the 12-month high (provisional), to be tested against a 3/6/12-month blend and a 52-week-high variant.
- **Rationale:** Keeps the build moving while letting data decide where it can. Candidate lists are fixed before testing, and results are confirmed on a later period, to limit over-testing.
- **Limits:** survivorship bias in free price data (paid delisted-company data considered at 2.6); few independent sell-off episodes; no free history of analyst estimates, so Expectations can't be backtested; EDGAR fundamentals only from ~2009 ⚠️.
- **Sources:** George & Hwang (2004) JF ✓; Sullivan, Timmermann & White (1999) JF ✓ (data-snooping); step 1.5 discussion.

## D-018 · Peer selection: 10-K text similarity + user overrides
- **Date:** 2026-12-20
- **Decision:** How each stock's 2–6 closest peers are chosen.
- **Options considered:** (a) industry label (Yahoo/SIC) + closest market cap; (b) highest return correlation; (c) 10-K business-description similarity (Hoberg & Phillips method on fresh EDGAR filings), with user overrides and (a) as fallback.
- **Choice:** (c).
- **Rationale:** Business-description similarity is the best-supported free way to identify real competitors. Fixed labels are too broad for tech. Correlation-based peers are circular for the market/industry/company breakdown (D-009). Investor co-search peers (Lee, Ma & Wang 2015) performed best in research, but the SEC search logs they need appear to be no longer published ⚠️ NEEDS CONFIRMATION. GICS is proprietary.
- **Details:** Refreshed yearly per 10-K; 20-F business section for foreign filers; fallback to (a) for firms without a usable filing; overrides in config; the Hoberg-Phillips TNIC file (free, coverage to 2023, terms unconfirmed ⚠️) used only as a cross-check.
- **Sources:** Hoberg & Phillips (2016), "Text-Based Network Industries and Endogenous Product Differentiation," JPE ◦; Hoberg-Phillips Data Library https://hobergphillips.tuck.dartmouth.edu/tnic_basedata.html; Lee, Ma & Wang (2015) JFE 116(2) ✓ https://ideas.repec.org/a/eee/jfinec/v116y2015i2p410-431.html; Bhojraj, Lee & Oler (2003) JAR 41(5) ✓ https://ideas.repec.org/a/bla/joares/v41y2003i5p745-774.html

## D-019 · Expectations component: four parts, rating changes scored, targets shown, matched window
- **Date:** 2026-12-20
- **Decision:** Contents, analyst-action treatment, window and thin coverage for Expectations.
- **Options considered:** Contents: (a) four parts / (b) EPS revision size only / (c) breadth only. Analyst actions: (a) net rating changes scored at a small weight, targets displayed / (b) score both / (c) display only. Window: (a) Yahoo 90-day history, then since the 12-month high once our snapshots exist; <3 analysts → component left out with a badge / (b) fixed 90 days, thin coverage = neutral 50.
- **Choice:** (a), (a), (a). Weighting rating changes by analyst/broker track record was requested by the user; how to do it is decided separately (next entry).
- **Rationale:** Revisions and earnings surprises predict returns and drive momentum. Rating changes carry information; levels mostly don't. Target prices follow the share price, so scoring them would double-count the fall. Matching the window to Punished implements the original disconnect idea. A fake neutral score would lift thinly covered names.
- **Sources:** Chan, Jegadeesh & Lakonishok (1996) JF ✓; Jegadeesh, Kim, Krische & Lee (2004) JF ✓; Barber, Lehavy & Trueman (2010) Financial Management ✓; Brav & Lehavy (2003) JF ✓; Novy-Marx (2015) NBER WP 20984 ✓. yfinance field names ⚠️ NEEDS CONFIRMATION at 2.4.

## D-020 · Analyst quality: free broker scorecard weights rating changes
- **Date:** 2026-12-20
- **Decision:** How to grade analyst quality (user's pollster-rating idea) and use it.
- **Options considered:** (a) free broker scorecard (call accuracy, target accuracy, independence; shrinkage toward average) weighting rating changes; (b) (a) + paid per-analyst EPS accuracy data now; (c) no grading.
- **Choice:** (a). Paid per-analyst data reconsidered at 2.6 with the other paid-data questions.
- **Rationale:** Analyst skill differs measurably, and the market under-weights accurate but little-known analysts. Free data has dated broker-level rating changes but no individual estimates. Shrinkage prevents lucky streaks from looking like skill; using only completed outcome windows prevents look-ahead. Testable in the Phase 3 study.
- **Limits:** grades firms, not people; rating-history depth and target fields in yfinance ⚠️ NEEDS CONFIRMATION at 2.4; the celebrity-analyst effect weakened after 2003 in later work.
- **Sources:** Stickel (1992) JF 47(5) ✓ https://ideas.repec.org/a/bla/jfinan/v47y1992i5p1811-36.html; Clement (1999) JAE 27(3) ✓ https://ideas.repec.org/a/eee/jaecon/v27y1999i3p285-303.html; Gleason & Lee (2003) The Accounting Review 78(1) ✓; Hilary (2014) working paper (celebrity effect fades) https://unine.ch/iaf/wp-content/uploads/sites/38/UNINE_IAF_DAR2014_hilary_add.pdf

## D-021 · Intact: core + early warnings, TTM + latest quarter, own-past baseline
- **Date:** 2026-12-20
- **Decision:** Measures, periods and baseline for the Intact component.
- **Options considered:** Measures: (a) core three / (b) core + early warnings (billings, RPO, receivables vs sales) / (c) revenue and margins only. Periods: (a) TTM change + latest-quarter year-over-year check / (b) annual only / (c) quarter vs previous quarter. Baseline: (a) own past, peers shown / (b) peer-relative / (c) blend.
- **Choice:** (b), (a), (a). The user also asked for a forward-looking part; decided separately (next entry).
- **Rationale:** A break in growth, not its level, is the warning sign (investors over-extrapolate growth). AI damage shows in billings and contracted revenue before reported revenue. Year-over-year comparisons cancel seasonality. A peer-relative baseline would hide industry-wide deterioration.
- **Sources:** Lakonishok, Shleifer & Vishny (1994) JF ✓ https://ideas.repec.org/a/bla/jfinan/v49y1994i5p1541-78.html; Abarbanell & Bushee (1997) JAR ✓ https://econpapers.repec.org/RePEc:bla:joares:v:35:y:1997:i:1:p:1-24 and (1998) TAR; Lev & Thiagarajan (1993) JAR ◦; Dorey, Kim & Shin (2017) Managerial Finance ✓ (returns faded post-publication) https://www.emerald.com/insight/content/doi/10.1108/MF-05-2016-0142/full/html; deferred-revenue evidence via secondary citation ⚠️.

## D-022 · Intact forward-looking part: contracted revenue, insider buying, staged guidance
- **Date:** 2026-12-20
- **Decision:** Which forward-looking inputs Intact uses (user requested a forward-looking part).
- **Options considered:** (1) contracted revenue visibility (current RPO growth vs revenue, coverage); (2) management guidance trend from 8-K releases; (3) analysts' expected growth path (next 12 months vs last 12 months); (4) opportunistic insider buying (Form 4).
- **Choice:** Score (1) and (4); build (2) in Phase 4, displayed first and scored only after extraction accuracy is verified; (3) not used.
- **Rationale:** Adds information about the future from sources independent of the analysts already used in Expectations: signed contracts, management's own money, and management's outlook. Insider purchases have strong evidence (opportunistic trades ≈0.8%/month; sales uninformative) and are backtestable from free Form 4 history.
- **Sources:** Cohen, Malloy & Pomorski (2012) JF 67(3) ✓ https://econpapers.repec.org/RePEc:bla:jfinan:v:67:y:2012:i:3:p:1009-1043; Lakonishok & Lee (2001) RFS 14(1) ✓ https://ideas.repec.org/a/oup/rfinst/v14y2001i1p79-111.html; Patell (1976), Penman (1980) on guidance ◦; Michel (2014) working paper on overreaction to guidance ⚠️.

## D-023 · Cheap: three-yield blend, 50% universe / 50% peers, growth-adjusted EV/GP fallback
- **Date:** 2026-12-20
- **Decision:** Measures, comparison basis and loss-maker fallback for Cheap.
- **Options considered:** Measures: (a) EBIT/EV + (FCF−SBC)/EV + forward earnings yield / (b) EBIT/EV only / (c) EBIT/EV + (FCF−SBC)/EV. Comparison: (a) 50% universe rank + 50% peers/industry, own history shown only / (b) thirds incl. own history / (c) peers/industry only. Fallback: (a) growth-adjusted EV/gross profit / (b) EV/sales / (c) omit Cheap for loss-makers.
- **Choice:** (a), (a), (a).
- **Rationale:** EBIT/EV has the strongest evidence; FCF − SBC charges for stock-based pay; the forward yield addresses stale trailing earnings after shocks. Ranking across the universe equals a market comparison on any given day and catches whole-industry cheapness; within-industry comparison has the strongest predictive evidence. Own history would double-count the price fall. Gross profit is the most meaningful top line for loss-makers, and the growth adjustment avoids labelling slow growers cheap.
- **Open:** size of the adjusted-EPS/SBC distortion in the forward measure ⚠️ (3.1).
- **Sources:** Loughran & Wellman (2011) JFQA ✓; Gray & Carlisle (2012) ✓; Asness, Porter & Stevens (2000) ✓; Novy-Marx (2013) JFE ◦; Lev & Srivastava (2022) CFR ✓. See research/1.3_value_investing_brief.md.

## D-024 · Quality and Dilution: separate components; GP/operating assets + stability; share-count change
- **Date:** 2026-12-20
- **Decision:** Quality measure, dilution measure, and whether they form one component or two.
- **Options considered:** Quality: (a) gross profit ÷ operating assets + 5-year margin stability / (b) gross profit ÷ total assets / (c) ROIC. Dilution: (a) change in split-adjusted basic shares, per year over 3 years / (b) net payout yield / (c) both. Structure: (a) two components (six in total) / (b) one combined.
- **Choice:** (a), (a), (a). Amends D-012: the index now has six components.
- **Rationale:** Gross profitability predicts returns about as well as value; removing cash from assets avoids penalizing cash-rich tech (departure from the paper, tested in Phase 3). Stability adds the "safe" part of quality. Share-count change is among the strongest return predictors and captures stock-based pay net of buybacks; basic shares avoid price-driven swings in the diluted count. Payout yield rewards buybacks that merely offset stock pay. A separate slider lets dilution be weighted on its own.
- **Sources:** Novy-Marx (2013) JFE 108(1) ✓ https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:1:p:1-28; Asness, Frazzini & Pedersen (2019) RAST 24(1) ✓ https://link.springer.com/10.1007/s11142-018-9470-2; Hou, Mo, Xue & Zhang (2019) NBER WP 26060 ✓ (critique); Pontiff & Woodgate (2008) JF 63(2) ✓ https://ideas.repec.org/a/bla/jfinan/v63y2008i2p921-945.html; Boudoukh, Michaely, Richardson & Roberts (2007) JF 62(2) ✓ https://econpapers.repec.org/RePEc:bla:jfinan:v:62:y:2007:i:2:p:877-915

## D-025 · Bookmark scope: any US-listed SEC filer, with safeguards
- **Date:** 2026-12-20
- **Decision:** Which stocks can be bookmarked to the Watchlist.
- **Options considered:** (a) US-listed tech only; (b) any US-listed stock/ADR filing with the SEC, with safeguards; (c) any stock worldwide.
- **Choice:** (b).
- **Rationale:** Meets the user's request to follow any stock while staying honest. Price-based parts work for all stocks. Peers come from all SEC filers by business-description similarity. Metrics that don't fit a business model (banks, REITs, non-subscription firms) show "not applicable" instead of a misleading score. Non-tech names never enter the Discover ranking or alerts. Option (c) would mostly produce blank scores (no SEC filings, patchy free data).
- **Open:** exact list of "not applicable" metrics by business type (3.1).
- **Sources:** Step 1.5 discussion; D-007, D-018.

## D-026 · Stabilization score: four inputs; labels by explicit rules
- **Date:** 2026-12-20
- **Decision:** Inputs to the Stabilization score and how the Still falling / Basing / Recovering labels are defined.
- **Options considered:** Inputs: (a) moving-average distance, 50-day slope (small weight), strength vs industry 1–3 months, volatility easing / (b) (a) + company-specific 12-1 momentum / (c) moving-average distance only. Labels: (a) bands of the score / (b) explicit rules.
- **Choice:** (a) and (b).
- **Rationale:** Each input answers a different part of "has the selling stopped?"; momentum would mostly repeat the size of the fall. Explicit rules make each label explainable. Price-only, so fully backtestable in Phase 3.
- **Sources:** Avramov, Kaplanski & Subrahmanyam (2021) RFE ✓; Sullivan, Timmermann & White (1999) JF ✓; Asness, Porter & Stevens (2000) ✓; Daniel & Moskowitz (2016) JFE ✓; Blitz, Huij & Martens (2011) JEF ◦. See research/1.4_technical_analysis_brief.md.

## D-027 · Capex check: who, measures, flag rule
- **Date:** 2026-12-20
- **Decision:** Concrete measures and rules for the capex sustainability check (D-010).
- **Options considered:** Who: (a) top ~20–25% by capex intensity / (b) fixed cutoff / (c) hand-picked list. Measures: (a) proposed set incl. incremental ROIC / (b) drop incremental ROIC. Flag rule: (a) 2+ reds on questions 1–4, adjustment only if 1 and 2 aren't red, question 5 as context / (b) 2+ reds on all five / (c) funding red alone.
- **Choice:** (a), (a), (a).
- **Rationale:** A relative cutoff adapts and catches new build-outs. Incremental ROIC is the most direct test of whether spending pays off. Counting the industry-wide reading would penalize every heavy spender together in a boom. Funding alone would miss well-funded empire building (Titman, Wei & Xie 2004).
- **Assumptions:** incremental-ROIC hurdle rate ⚠️ is a config assumption calibrated in Phase 3; RPO, lease and segment coverage ⚠️ to confirm at 2.4.
- **Sources:** See D-010 and research/1.3_value_investing_brief.md §3b.

## D-028 · Phase 1 approved
- **Date:** 2026-12-20
- **Decision:** Close Phase 1 (methodology) and move to Phase 2 (data audit and calibration).
- **Choice:** Approved by user after the Phase 1 recap. Open items carried forward are listed in the recap and in CLAUDE.md.
- **Sources:** —

## D-029 · Repo visibility: public, with safeguards
- **Date:** 2026-12-20
- **Decision:** Public or private GitHub repo (account igoreflor1990).
- **Options considered:** (a) public repo, free Pages and Actions, with safeguards; (b) private repo + GitHub Pro (paid; price not shown on GitHub's pricing page, ~$4/month per secondary sources ⚠️).
- **Choice:** (a).
- **Rationale:** On Free, Pages requires a public repo. On Pro, the Pages site is still public (private publishing needs an organization on Enterprise Cloud), so paying would only hide code and data history. Public repos get unlimited free standard Actions minutes. The 60-day inactivity rule for scheduled workflows in public repos is avoided by the daily data commits (confirmed in GitHub docs).
- **Safeguards:** "don't index" tag on the site; secrets only in GitHub's encrypted settings, never in files; commits use the GitHub no-reply email; a config switch to hide the Watchlist section from the public site (default decided in Phase 5).
- **Sources:** https://docs.github.com/en/get-started/learning-about-github/githubs-plans ; https://github.com/pricing ; https://docs.github.com/en/billing/concepts/product-billing/github-actions ; https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows

## D-030 · Universe: core tech + internet platforms; peak-size floor; foreign companies included
- **Date:** 2026-12-20
- **Decision:** Industries, size and liquidity floors, and foreign-company treatment for the Discover universe.
- **Options considered:** Industries: (A) core tech, 8 Yahoo industries / (B) A + internet platforms, with an always-include list / (C) B + hardware supply chain. Size: (a) peak ≥ $2B in 12 months, ≥ $1B now, ≥ $10M/day / (b) ≥ $2B now / (c) peak ≥ $2B, any size now. Foreign: (a) include all US-exchange-listed, with partial-data handling / (b) US quarterly (10-K/10-Q) filers only / (c) US-HQ only.
- **Choice:** (B), (a), (a). About 273 US-HQ / 358 total names on 2026-12-20.
- **Rationale:** Alphabet, Meta and Amazon (key AI-capex names) sit outside Yahoo's Technology sector. A current-size floor would drop stocks exactly as they become punished. Liquidity doesn't bind above $2B (10th percentile ≈ $31M/day). TSMC, ASML, SAP, Arm and Shopify are central to the AI narrative; missing parts for foreign issuers are skipped, not guessed.
- **Sources:** research/2.2_universe_source_brief.md (Nasdaq Trader symbol directory; Yahoo screener via yfinance 1.9.0). Yahoo terms of use ⚠️ reviewed at 2.3.

## D-031 · SEC contact: a dedicated mailbox, stored privately
- **Date:** 2026-12-20
- **Decision:** Which contact identifies the pipeline in SEC EDGAR requests (the SEC requires a name and email; max 10 requests/second).
- **Options considered:** (a) user's email with a "+sec" tag; (b) a separate mailbox the user creates; (c) GitHub no-reply address.
- **Choice:** (b). The user creates the mailbox and enters it in the local `.env` file (never committed; `.env.example` shows the format). The GitHub Actions secret is added by the user at step 5.4.
- **Rationale:** Keeps the user's main address out of SEC logs while meeting the SEC's request for a monitored contact; (c) risks being blocked.
- **Sources:** https://www.sec.gov/os/accessing-edgar-data ; https://www.sec.gov/filergroup/announcements-old/new-rate-control-limits

## D-032 · Yahoo (yfinance) kept as a source, with limited public exposure
- **Date:** 2026-12-20
- **Decision:** How to handle Yahoo's terms of use, which prohibit automated access without permission (ToS §2(d)(9)) and reproducing or distributing content (§2(d)(8)), given a daily automated pipeline and a public site.
- **Options considered:** (A) keep Yahoo; the public site shows only our own scores, ranks and SEC-sourced figures, not Yahoo's raw estimate or rating tables; swappable data layer; revisit paid options at 2.6. (B) bring 2.6 forward and plan a paid licensed source. (C) keep Yahoo but make the dashboard private.
- **Choice:** (A). The user accepts the residual terms risk for a personal research tool.
- **Rationale:** Free, no change to the method; Yahoo uniquely provides free estimate history (eps_trend 7/30/60/90 days) and rating changes with firm names (needed for D-020). Swappable source code makes a later move to a paid provider cheap if Yahoo blocks access or the user changes their mind.
- **Implications:** the public dashboard shows derived scores and SEC figures. Prices and charts on the public site are to be reviewed at Phase 5. Financial statements come from SEC (Yahoo holds only 4–5 years / 5–7 quarters, and mixes EPS definitions).
- **Sources:** https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html ; https://github.com/ranaroussi/yfinance ; research/2.3_source_briefs.md

## D-033 · SEC EDGAR adopted as the main source for statements, filings, insider trades and 10-K text
- **Date:** 2026-12-20
- **Decision:** Main source for financial statements, filing dates, Form 4 insider trades and 10-K business descriptions.
- **Options considered:** (a) SEC EDGAR (XBRL company facts, submissions, filing documents); (b) look for an alternative (Yahoo statements alone hold only 4–5 years / 5–7 quarters and mix EPS definitions).
- **Choice:** (a). Yahoo statements are used only as a cross-check, plus the D-034 fallback.
- **Rationale:** Free, official, reusable on a public site. History from ~2009–2011 for long-listed companies supports the 3-year checks and a validation study from ~2010. RPO, leases, deferred revenue and Form 4 are present for all three samples (MSFT, RNG, BRZE). Requires per-figure fallback tag lists (companies change tags) and deriving quarters from year-to-date values.
- **Sources:** research/2.3_source_briefs.md ; https://www.sec.gov/edgar/sec-api-documentation ; https://www.sec.gov/files/about/webmaster-faq.htm

## D-034 · Foreign annual-report filers (20-F/40-F) stay in Discover, with a Yahoo quarterly fallback
- **Date:** 2026-12-20
- **Decision:** Treatment of the 70 foreign-HQ universe names that file annual reports only (20-F/40-F), often under IFRS and in local currency, with no Form 4.
- **Options considered:** (A) keep them in Discover; SEC annual figures plus Yahoo quarterly figures, converted to USD, with a visible label, and dropped if the newest data is over 15 months old. (B) Watchlist only; Discover ranks 10-K filers only (~290). (C) SEC annual data only.
- **Choice:** (A). Insider buying is not available for them (no Form 4) and is skipped, not guessed. The 3 names with no recent EDGAR filings (SKHY, BSP, IQMX on 2026-12-20) fail the SEC-filer rule (D-025).
- **Rationale:** Keeps TSMC, ASML, SAP and Arm in the screen with recent numbers (Yahoo quarterly data runs through Sept 2026 for all four), while the label and staleness cutoff make the weaker data visible.
- **Sources:** research/2.3_source_briefs.md (probe of 89 foreign-HQ names: 16 file 10-K, 67 20-F, 3 40-F, 3 nothing recent).

## D-035 · Industry benchmark: our own equal-weight industry averages; funds shown for reference
- **Date:** 2026-12-20
- **Decision:** What each stock's industry baseline is (used in the market/industry/company breakdown; not in the score, per D-015).
- **Options considered:** (A) equal-weight average of universe stocks in the same Yahoo industry, excluding the stock itself; industries under 8 names merged into a neighbour; matching fund (IGV, SOXX, FDN) shown for reference. (B) index funds only, XLK where none fits. (C) funds for software/semis/internet, own averages for the rest.
- **Choice:** (A). Market benchmark stays the S&P 500 (D-015), measured with SPY dividend-adjusted prices. Merges on the 2026-12-20 probe: Consumer Electronics (4) → Computer Hardware; Electronic Gaming (3) → Internet Content & Information.
- **Rationale:** Covers all 11 industries and matches our classification; no clean fund exists for IT services, communication equipment, computer hardware or internet retail; cap-weighted funds are dominated by a few mega-caps. Software (IGV −1.6%) and semis (SOXX +53.3%) diverged over 12 months, so one tech benchmark would mislabel both. Limitation: built from today's universe, so historical averages carry survivorship bias; the Phase 3 study uses fund prices for history.
- **Sources:** research/2.3_source_briefs.md (Yahoo prices of SPY, RSP, QQQ, XLK, IYW, IGV, SOXX, SMH, XLC, FDN, ESPO).

## D-036 · Backup price source: free Tiingo account, daily cross-check
- **Date:** 2026-12-20
- **Decision:** Backup price source in case Yahoo blocks access (risk accepted in D-032).
- **Options considered:** (A) free Tiingo account (500 symbols/month, 50 requests/hour, 1,000/day, personal use only), cross-checking ~40 stocks/day against Yahoo, with Tiingo Power ($30/month for individuals) as the tested upgrade route. (B) no backup; rely on staleness alerts. (C) Tiingo Power now. Keyless sources failed on 2026-12-20: Stooq shows a bot-verification challenge (not bypassed); Nasdaq.com's API refuses scripts. Alpha Vantage free allows only 25 requests/day.
- **Choice:** (A). The user creates the account and adds the key themselves (local .env now; GitHub secret at 5.4).
- **Rationale:** Free; catches bad Yahoo prices (e.g., split errors); makes a switch fast if Yahoo breaks. Tiingo's terms ("Internal Use Only": may not display or share the data) mean Tiingo prices are used for checks, not shown on the public site.
- **Sources:** https://www.tiingo.com/about/pricing ; https://www.tiingo.com/documentation/end-of-day ; https://www.alphavantage.co/premium/ ; https://www.alphavantage.co/support/ (all read 2026-12-20).

## D-037 · When SEC lacks a figure, use Yahoo's as a labelled fallback
- **Date:** 2026-12-20
- **Decision:** What the pipeline does when SEC XBRL data lacks a figure the method needs.
- **Options considered:** (A) SEC first; Yahoo's statement figure only where SEC has none, marked "from Yahoo" on the stock page. (B) SEC only; missing parts greyed out and their weight redistributed. (C) change the metrics to measures SEC always has (e.g., net PP&E ÷ depreciation for asset life).
- **Choice:** (A). At step 3.1, the two sources are compared on companies that report both, to measure definition differences ⚠️.
- **Rationale:** The coverage test (2026-12-20) found gross profit missing in SEC data for 28 companies (8%; e.g., INTU, WDAY, CDNS, HPE: no gross-profit line), with Yahoo holding it for 25. Gross PP&E is missing for 17 of the 76 capex-heavy names (incl. AMZN, TSM), and Yahoo has it for all 6 checked. Debt is unidentifiable for 45 (mostly no current debt). (A) keeps the agreed metrics with near-full coverage; (C) would weaken the capex check.
- **Sources:** research/2.4_coverage_report.md

## D-038 · Punished gate at −25%; round-trips kept with a label
- **Date:** 2026-12-20
- **Decision:** (1) cutoff for the Punished entry gate; (2) treatment of round-trips (stocks far below their 12-month high that still beat the market over 12 months).
- **Options considered:** (1) fixed −25% / fixed −20% / bottom third of the universe (−42% on 2026-12-18). (2) keep with a visible label / exclude (also require 12-month underperformance) / switch to a 3/6/12-month blend now.
- **Choice:** fixed −25%; round-trips kept with a "round-trip: still +X% over 12 months" label.
- **Rationale:** The measure is already relative to the beta-adjusted market, so a fixed bar is a relative cutoff with a stable meaning; fewer names pass in calm markets, which is correct. On 2026-12-18 data: 183 of 339 pass (median universe stock 29% below its 12-month high; semi equipment median −50% after a June peak, software infrastructure −10%). 57 passing names are round-trips (e.g., MU, SNDK, DELL); Cheap penalises those still expensive, and the Phase 3 study tests whether round-trips recover differently. Excluding them now would pre-judge that test (D-017).
- **Sources:** pipeline/punished.py; cache/punished.csv (Yahoo total-return prices, SPY benchmark, Blume-adjusted 2-year weekly beta).

## D-039 · Enough-data gate: all six components; capex check acts on the top 25%
- **Date:** 2026-12-20
- **Decision:** (1) how many of the six index components must be computable, with fresh data, for Discover ranking; (2) which companies the capex check acts on.
- **Options considered:** (1) all 6 + fresh / 5 of 6 + fresh, the missing weight spread over the others / 4 of 6 + fresh. (2) top 25% by capex intensity / top 20% / fixed ≥ 10% of revenue.
- **Choice:** (1) all 6 + fresh (user's choice; recommendation was 5 of 6). (2) top 25% (≥ 5.9% of revenue on 2026-12-18 data; 80 names).
- **Rationale:** (1) Every ranked stock is measured on the same complete basis. On 2026-12-18: 295 of 339 pass; 160 are also punished. The most common missing component is Dilution (recent listings with under 4 years of share counts, e.g., CRWV, FIG), so recent listings enter Discover once their data is complete; until then they can be bookmarked to the Watchlist. "Fresh" = newest figures ≤ 15 months old (Yahoo quarterly counts for foreign annual filers). Expectations remains subject to D-019's thin-coverage rule. (2) Matches D-027's ~20–25%; false alarms are limited because the flag needs red on 2+ questions. Capex intensity on 2026-12-18: ORCL 121% (TTM), META 43%, TSM 42%, MSFT 39%, GOOGL 34%, AMZN 27%; median company 2.3%.
- **Sources:** cache/enough_data.csv, cache/capex_intensity.csv (from the 2.4 coverage run and SEC XBRL).

## D-040 · Stabilization label thresholds ("Balanced") and a fourth label, "Mixed"
- **Date:** 2026-12-20
- **Decision:** Thresholds for the explicit label rules (D-026), and what to call stocks that meet none of them.
- **Options considered:** Strict (steep slope 3%, flat ±1%, basing 20 days, recovering 15% off low) / Balanced (5%, ±2%, 15 days, 10%) / Loose (8%, ±3%, 10 days, 7%). Unmatched names: a fourth "Mixed" label with the blocking reading / fold into "Still falling".
- **Choice:** Balanced; "Mixed" with the blocking reading.
- **Rationale:** On 2026-12-18 the settings barely differ (183 punished names: Strict 160/3/11/9, Balanced 157/9/10/7, Loose 150/12/10/11 for Still falling/Basing/Recovering/unmatched) because the sell-off is ongoing (90 set a new 1-month low within 2 weeks; median 50-day average falling 9%/month). Balanced is the middle ground until the Phase 3 study tests the labels. "Mixed" avoids overstating risk for names that have stopped making new lows (e.g., AKAM, NTES).
- **Sources:** cache/stabilization_inputs.csv (Yahoo total-return prices).

## D-041 · No paid data for now; one month of Tiingo Power reconsidered at step 3.5
- **Date:** 2026-12-20
- **Decision:** Whether any paid data source is needed (step 2.6).
- **Options considered:** (A) stay free; decide at step 3.5 whether to buy one month of Tiingo Power ($30/month for individuals) if the free plan's limit (500 unique symbols/month, 50 requests/hour) makes the validation study too slow. (B) add the FMP × TipRanks Analyst Data partner module ($69/month, or $58.25/month billed yearly) for per-analyst grading. (C) Tiingo Power now.
- **Choice:** (A).
- **Rationale:** No free source fails a real requirement. Delisted-company prices, needed to avoid survivorship bias in the Phase 3 study, are available from Tiingo free: 8,791 US stocks that stopped trading, and Jan 2020 prices were returned for TWTR, ATVI, SPLK, VMW, XLNX, CTXS and ZEN, none of which Yahoo has. Ticker reuse (e.g., WORK) means matching by permanent IDs or SEC CIK. Per-analyst data can't be shown publicly without a separate FMP display licence, and its gain over firm-level grading (D-020) is unproven. No affordable source of historical consensus estimates was found; this stays a stated limit, and Expectations rests on research plus our own snapshots.
- **Sources:** research/2.6_free_vs_paid.md ; https://www.tiingo.com/about/pricing ; https://site.financialmodelingprep.com/pricing-plans ; https://site.financialmodelingprep.com/datasets/analyst-ratings-tipranks (read 2026-12-20).

## D-042 · Phase 2 approved
- **Date:** 2026-12-20
- **Decision:** Close Phase 2 (data audit and calibration) and move to Phase 3 (index build).
- **Choice:** Approved by the user after the Phase 2 recap (D-029 to D-041; open items carried forward in CLAUDE.md).

## D-043 · Beta: Blume adjustment (switchable to Vasicek); industry-average beta for short histories
- **Date:** 2026-12-20
- **Decision:** How beta is estimated for the Punished measure, and what beta stocks with under a year of weekly data get.
- **Options considered:** raw beta / Blume (⅔ raw + ⅓ × 1.0) / Vasicek (shrink toward the industry average, more when the estimate is noisy). Short history: Blume-adjusted industry-average beta / 1.0.
- **Choice:** Blume, with a config switch to Vasicek for the Phase 3 study to compare; industry-average beta for short histories, with a "short history" note.
- **Rationale:** On 2026-12-18 the method barely changes the gate (raw 179, Blume 183, Vasicek 180 pass; only AKAM, ASML and VSAT differ between Blume and Vasicek, all at the −25% line), because the market rose only ~6% since most peaks; it matters more after a market fall. Blume is standard and easy to explain. Median standard error of a raw beta is 0.28. Industry averages (e.g., ~1.7 for semiconductors) are a better guess than 1.0 for new listings.
- **Sources:** Blume (1971), "On the Assessment of Risk", Journal of Finance 26(1); Vasicek (1973), "A Note on Using Cross-Sectional Information in Bayesian Estimation of Security Betas", Journal of Finance 28(5); cache/beta_methods.csv.

## D-044 · Expectations formulas: price-at-window-start scaling, surprise ÷ price, skip revisions during fiscal-year glitches
- **Date:** 2026-12-20
- **Decision:** Exact formulas for the Expectations parts (D-019).
- **Options considered:** (1) divide EPS revisions by the price at the start of the 90-day window / by today's price. (2) surprise ÷ price / Yahoo's % surprise. (3) when Yahoo's fiscal-year labels are inconsistent right after a year-end: skip revision size until consistent / use the next-year row only.
- **Choice:** window-start price; surprise ÷ price; skip until consistent (breadth and surprise still count; note shown).
- **Definitions:** next-12-months (NTM) EPS = w × this-fiscal-year consensus + (1 − w) × next-year consensus, w = share of the current fiscal year remaining, same w for now and 90 days ago. Revision size = (NTM now − NTM 90 days ago) ÷ price 90 days ago. Breadth = average over this and next year of (up − down revisions in 30 days) ÷ analysts. Surprise = (actual − estimate) ÷ price, latest quarter within 200 days. Inconsistency test: Yahoo's EPS-trend "this year" differs > 2% from its earnings-estimate "this year".
- **Rationale:** Today's price inflates revisions for the steepest fallers (DELL, SNDK, UCTT reach the top 20 only that way; median fall −68%), partly double-counting Punished; the rankings otherwise correlate at 0.996. % surprise explodes near zero EPS. Glitch affected ADBE and PLAB on 2026-12-20 and will affect most December year-end companies in Jan–Feb.
- **Worked example:** CRM (2026-12-18): NTM EPS $16.25 vs $16.10 90 days ago, ÷ $237.25 = +0.06%; breadth +0.51; Q3 surprise ($4.14 vs $3.45) ÷ price = +0.36%.
- **Sources:** cache/estimates/2026-12-20.json, cache/expectations_parts.csv (Yahoo via yfinance).

## D-045 · Rating changes dropped from the score (shown as context); broker grading not used — revises D-019/D-020
- **Date:** 2026-12-20
- **Decision:** Whether net rating changes, weighted by broker track record (D-019, D-020), stay in the Expectations score.
- **Options considered:** (A) drop from the score; list recent rating changes on the stock page without grades; re-test at 3.5. (B) keep at a small weight, equal-weighted. (C) keep grade-weighted as agreed.
- **Choice:** (A).
- **Evidence:** 9,934 upgrades/downgrades on 337 universe stocks since 2012 (Yahoo, 269 firms), scored by the stock's return vs SPY over the next 6 and 12 months. After upgrades +5.2% / +9.7%; after downgrades +5.3% / +10.0%; difference ≈ 0 (both positive due to survivorship). Across the 99 firms with ≥ 10 calls, firm averages spread ±8.0% (6m) vs ±8.6% expected from luck alone, so the implied true-skill spread is ≈ 0. Out of sample (graded on pre-2021 calls, tested 2021+): top-minus-bottom-third gap +1.8% at 6m, but the 90% bootstrap range is −1.6% to +3.9%; at 12m the order reverses. Limits: current companies only (no delisted), Yahoo's call coverage, overlapping windows. The research found drift up to ~6 months after downgrades (Womack 1996); not found here at 6–12 months.
- **Rationale:** Weighting by broker grade would weight by noise, and rating changes added no predictive value at the 12-month horizon. Estimate revisions, breadth and surprise remain. Reversible: the Phase 3 study re-tests rating changes and broker grading with Tiingo's delisted-company prices.
- **Sources:** cache/rating_calls_graded.csv; Womack (1996), "Do Brokerage Analysts' Recommendations Have Investment Value?", Journal of Finance 51(1).

## D-046 · Intact edge cases: acquisitions and one-off charges
- **Date:** 2026-12-20
- **Decision:** How Intact treats (1) companies whose growth is partly bought and (2) one-off charges in operating margin.
- **Options considered:** (1) leave out revenue-growth measures for 4 quarters and label "acquisition-distorted" / keep all, label only. (2) add back impairments only / add back impairments and restructuring / reported figures.
- **Choice:** (1) leave out growth measures for 4 quarters + label; margins and cash still count. Trigger: goodwill up > 10% of prior total assets, or cash paid for acquisitions > 10% of prior revenue (12 months). (2) add back impairments only (largest single impairment tag, to avoid double counting).
- **Rationale:** On 2026-12-20, 45 companies trigger the acquisition test, 26 of them punished (e.g., NOW: acquisitions 79% of prior revenue; CRM 36%; also PANW, ADSK, CDNS, TEAM, CRWD). Bought revenue would make Intact look healthier than the organic business, a classic value-trap disguise, and organic growth can't be computed (only 9 companies tag acquired revenue). Impairments are non-cash write-downs of past spending that distort a single year; restructuring recurs in tech and costs cash. 17 companies had one-offs > 2% of revenue (median 3.4%).
- **Also found:** contracted revenue due within 12 months (current RPO) is tagged by only 9 companies in SEC's machine-readable data, so the forward-looking part uses total RPO.
- **Sources:** pipeline/intact.py; cache/intact_parts.csv (SEC XBRL).

## D-047 · Intact forward-looking: one RPO measure (total RPO); insider buying = officers/directors, ≥ $25k, 6 months — revises D-022
- **Date:** 2026-12-20
- **Decision:** (1) How contracted revenue (RPO) enters Intact, given the data. (2) Which insider purchases count.
- **Options considered:** (1) A: total RPO growth − revenue growth, scored once, coverage and 12-month share shown / B: 12-month share where readable from text, total RPO elsewhere / C: context only. (2) officers and directors, ≥ $25k, 6 months / also 10% holders / 12-month window.
- **Choice:** (1) A. (2) officers and directors, non-routine open-market purchases ≥ $25k, last 6 months; measure = number of distinct buyers; bonus only (no buying = neutral; sales ignored).
- **Evidence (1):** current (12-month) RPO, agreed in D-022, is tagged by only 9 companies in SEC XBRL; a text reader found the 12-month share in the latest 10-Q/10-K for 60 of 151 companies that report total RPO. Total RPO coverage isn't comparable across companies (ORCL 8.2× revenue, CRM 1.4×). RPO growth − revenue growth was already an early warning, so it is now counted once.
- **Evidence (2):** SEC Insider Transactions Data Sets 2020–2026Q3: 4,954 open-market purchases on 237 universe companies; in the last 12 months 580 purchases, only 2 routine. 10% holders (funds) dominate dollar totals. Officer/director purchase events (960, 2020–2025) were followed by a 12-month return +3.5% above the median universe stock over the same dates (90% bootstrap range +0.3% to +7.0%; 55% beat it); 6-month +0.9% (range includes 0). Current companies only (survivorship), overlapping windows. On 2026-12-20, 27 companies qualify (20 with 1 buyer, 5 with 2, 2 with 4).
- **Rationale:** consistent measure across companies without double counting; insider evidence supports a small bonus-only weight focused on management, not funds.
- **Sources:** SEC Insider Transactions Data Sets (sec.gov/data-research/sec-markets-data/insider-transactions-data-sets); cache/rpo_text.csv; cache/insider_events_off.csv; Lakonishok & Lee (2001), "Are Insider Trades Informative?", Review of Financial Studies 14(1); Cohen, Malloy & Pomorski (2012), "Decoding Inside Information", Journal of Finance 67(3).

## D-048 · Peer groups: fixed 5 peers by TF-IDF business-text similarity
- **Date:** 2026-12-20
- **Decision:** (1) how many close peers each stock gets; (2) the text-similarity method (refines D-018).
- **Options considered:** (1) fixed 5 / 2–6 with a relative cutoff (within 70% of the best match) / fixed 3. (2) TF-IDF weighting (distinctive words count more) / original Hoberg & Phillips (binary word sets).
- **Choice:** fixed 5; TF-IDF. "Weak peers" label when the best match scores below 0.10 (9 companies on 2026-12-20, e.g., ROP, IT, MANH, MNDY). User overrides in config.toml [peers].
- **Evidence:** quality checks not used for selection. Peer #1→#6 share Yahoo's industry 58%, 51%, 52%, 53%, 46%, 46% (chance 16%); their 2-year weekly return correlation 0.49→0.40 (random pair 0.22), so #5 is nearly as good as #2. The relative cutoff would leave 115 companies with only 2 peers. TF-IDF vs binary: 52% vs 48% same industry; 0.45 vs 0.42 correlation. Removing boilerplate sections (employees, regulation) did not help. A fixed absolute similarity threshold doesn't work (at 0.20, 242 companies would have < 2 peers).
- **Text source:** 10-K Item 1 / 20-F Item 4 from the latest annual report (274 + 49 companies); Yahoo's business summary as a labelled fallback where the report can't be read or there is none (16). The text reader was rebuilt (pipeline/text.py): failures fell from 43 (13%) to 6 (2%).
- **Sources:** Hoberg & Phillips (2016), "Text-Based Network Industries and Endogenous Product Differentiation", Journal of Political Economy 124(5); cache/peer_similarity.pkl.

## D-049 · Cheap formulas: SBC-adjusted forward yield; EV from SEC without leases; peer + industry gaps averaged
- **Date:** 2026-12-20
- **Decision:** (1) whether to adjust consensus forward EPS for stock-based pay (open ⚠️ from D-023); (2) how enterprise value is built; (3) how the "vs peers and industry" half of Cheap is measured.
- **Options considered:** (1) subtract after-tax SBC / leave as is. (2) SEC debt and cash, no leases, Yahoo fallback / include leases / Yahoo EV as is. (3) average of peer gap and industry gap / peers only / industry only.
- **Choice:** (1) forward yield − SBC × (1 − 21%) ÷ market cap. (2) EV = market cap + total debt − cash and short-term investments (SEC, latest balance sheet); operating leases excluded; where SEC debt falls short of Yahoo's total debt minus leases by more than 5% of market cap, Yahoo's figure is used and labelled (32 companies on 2026-12-20, e.g., ORCL $135B vs $10B from SEC tags; DBX, SMCI). (3) yield − median of the 5 peers and yield − industry median (excluding the stock), averaged, ranked across the universe.
- **Evidence:** after-tax SBC = median 17% of forward earnings; adjusting moves 92 of 322 stocks by a quintile (6 by two), e.g., WIX 10.7% → 3.1%, PINS 11.3% → 3.7%, ASAN 6.1% → −2.7%. Debt + leases from SEC match Yahoo within ±10% for 256 of 293 USD filers after the debt-tag fixes; SEC cash matches Yahoo (median ratio 1.00). Foreign forward EPS is in home currency per ADR: converted with the latest FX rate (19 companies). Unprofitable fallback fit (296 firms): log(EV/GP) = 1.90 + 1.49 × revenue growth (R² 0.11), i.e., 6.7× at 0% growth, 10.5× at 30%.
- **Worked example:** ADBE (2026-12-18): EV $78.9B; EBIT/EV 11.7%, (FCF − SBC)/EV 10.8%, SBC-adjusted forward yield 10.1%; 91st–97th percentile of the universe and 3.6–9.3 pp above peers and industry.
- **Sources:** pipeline/cheap.py; cache/cheap_parts.csv (SEC XBRL, Yahoo market cap, total debt and estimates).

## D-050 · Quality and Dilution formulas and edge cases
- **Date:** 2026-12-20
- **Decided by:** Claude under the working mode in D-051 (recommendations presented, user delegated technical calls).
- **Decision:** (1) goodwill in Quality's operating assets; (2) gross-margin steadiness with short histories; (3) Dilution for listings too new to measure; plus data handling found while building.
- **Options considered:** (1) keep / exclude goodwill. (2) 3–5 years (min 3) / require 5. (3) neutral (median) score with a "too new to measure" label / exclude under D-039.
- **Choice:** (1) keep goodwill: acquisition prices are capital employed; excluding it would flatter serial acquirers (OKTA, NCNO, U, GEN: goodwill 70–79% of operating assets); rank correlation of the two versions 0.89. (2) standard deviation of annual gross margin over the latest 3–5 fiscal years; below 3, Quality uses the main measure alone. (3) neutral with label until 4 quarters since listing exist; otherwise 9 punished names with every other component (e.g., FIG, STUB, PONY) would be excluded only for being new.
- **Data handling:** operating assets = total assets − cash, short-term and long-term investments. Gross profit falls back to Yahoo where SEC lacks it (24 companies); Yahoo agrees with SEC within ±2% in 160 of 169 same-period comparisons (closes the D-037 ⚠️ for gross profit). Split adjustment uses Yahoo's split history but skips spin-off "splits" (IBM 1.046, DELL 1.973, WDC 1.323). A unit-scale guard fixes filers that tagged shares in millions without scaling (UCTT). Recent listings (first SEC periodic report within 4 years, 38 companies) are measured from the first full quarter after listing, annualized, because pre-IPO basic shares exclude preferred stock that converts at the IPO (ALAB showed +70%/yr before the fix, +5.4%/yr after). SEC share data older than 456 days → Yahoo annual basic shares, labelled (13 companies, e.g., BILI, DUOL, TSM). Added the BasicAndDiluted weighted-shares tag.
- **Sources:** pipeline/quality.py; cache/quality_parts.csv.

## D-051 · Working mode: Claude decides technical details and iterates autonomously
- **Date:** 2026-12-20
- **Decision:** How decisions are made from step 3.1 onward.
- **Choice (user instruction):** Claude makes technical and methodological calls itself, tests them on data, runs parallel test agents, and keeps tuning assumptions and parameters, recording every change here with evidence. Objective restated by the user: use data-driven KPIs across fundamental and technical analysis to find stocks punished beyond their fundamentals that offer above-market returns over the mid to long term.
- **Still the user's:** anything that costs money; secrets; anything public-facing beyond what's already agreed; the items in the brief's "decided already" list; deletions of history.
- **Safeguard added by Claude:** parameter tuning follows a fixed validation protocol (METHODOLOGY.md, "How metric choices are validated") so repeated tuning on one history doesn't overfit: a held-out recent period untouched until final checks, walk-forward tests, a limited number of variants per question, and every variant tried is logged, not only the winner.

## D-052 · Autonomy settings: free Tiingo, local snapshots, push at checkpoints, report only when needed
- **Date:** 2026-12-20
- **Decision:** Four settings for the autonomous working mode (D-051).
- **Choices (user):** (1) stay on the free Tiingo plan (500 symbols/month, 50 requests/hour): delisted prices are added gradually, roughly 3 months for the full set; the study starts on what's available and states its survivorship coverage. (2) Daily Yahoo estimate snapshots are stored on this Mac only (not in any repo), via a local scheduled job; gaps when the Mac is off. (3) Claude commits and pushes to the public repo at checkpoints without asking (secrets and raw Yahoo data are checked out before each push). (4) Claude reports back only when it needs the user (money, secrets, public-facing changes) and with a recap at the end of the phase.
- **Options considered:** (1) one $30 Tiingo Power month. (2) private GitHub repo. (3) ask before each push. (4) report at each finished study / daily summary.

## D-053 · Phase 3 study, round 1: Punished is a gate only; equal weights; technicals separate; trap rules as labels
- **Date:** 2026-12-21
- **Decided by:** Claude (D-051), from four parallel tests on the point-in-time panel (research/3.5/T1–T4; 676 variants logged in cache/history/variants_log.jsonl). Survivors only so far (delisted companies still being added, D-052): results flatter weak names and understate disasters.
- **Findings (development 2012–2021 / validation 2022–2023, 12-month return vs SPY):**
  - Punished (T1): being punished did not predict outperformance. Punished names trailed other eligible names by 3.3 points (dev, t −1.4) and 11.0 (val); deeper falls were worse (rank correlation −0.06 / −0.15; share losing > 30% vs SPY rises from 10% to 31% across deciles). No alternative measure, threshold or beta method beat the defaults; −25% and Blume beta kept.
  - Technicals (T2): no momentum, reversal or Stabilization input predicted within punished names (|t| < 1.3 except distance above the 3-month low, which pointed the wrong way). Labels didn't separate outcomes. 3-month volatility separated the left tail (most volatile fifth: 43% lose > 30% in both periods vs 15–21% for the calmest).
  - Fundamentals (T3): Dilution was the most consistent signal (rank correlation +0.105 dev, t 1.75 / +0.090 val; least-diluting fifth lost > 30% in 16% / 24% of cases vs 35% / 43%). Quality ~0 / +0.05; Cheap ~0; Intact −0.06 / −0.01 (wrong sign; survivorship biases it this way). Equal weights across Intact, Cheap, Quality, Dilution: +0.032 / +0.077, better on validation than the in-sample fitted tilt (87% Dilution: +0.082 / +0.070). Cheap and Dilution correlate 0.41 (stock pay).
  - Trap flags (T4): none met the bar for exclusion. Insider buying (officers/directors, ≥ $25k, 6 months; 2020–2023 only): +10 / +21 points, share losing > 30% 24 / 20 points lower.
- **Choices:** Punished weight 0, kept as the entry gate. Default weights: Expectations, Intact, Cheap, Quality, Dilution 20 each (equal weighting is the robust choice when differences are noisy; Expectations rests on published research since it can't be tested historically). Insider buying counts double within Intact. Stabilization stays a separate timing score with zero index weight (D-011 confirmed); its labels describe the chart and are stated not to predict 12-month results. All trap rules (capex, leverage, receivables, short history, one-offs, burn plus dilution, extreme accruals, acquisition-distorted, round-trip, high volatility) are labels until re-tested with delisted companies. Judge the screen on 24 months as well as 12.
- **Recorded verification:** dilution and depth correlations recomputed independently by the main session (identical).

## D-054 · Phase 3 study, round 2: the disconnect idea failed; Dilution tilt and two filters adopted
- **Date:** 2026-12-21
- **Decided by:** Claude (D-051), from tests R2a and R2b (research/3.5). Survivors only; delisted companies still being added.
- **Findings:**
  - Disconnect (R2a): "price fell further than the business" predicted *worse* returns (rank correlation −0.098 dev / −0.075 val), because it is mostly the depth of the fall (correlation 0.60–0.82); with depth held fixed the fundamental side added nothing. "Sector-wide sell-off" could not be validated (one episode, 2022). The size of the company-specific part of the fall (smaller is better) held in both periods (+0.051, t 1.73 / +0.107) but is below the bar: pre-registered for round 3.
  - Portfolio (R2b): the round-1 index (top 15 punished names, 12-month hold) did not beat the equal-weight tech universe (−2.4 points dev, −7.6 val). Only one pre-listed variant passed the decision rule: 40% Dilution weight, excluding the most volatile fifth and acquisition-distorted names (+2.2 points a year over the base on dev, t 2.41, better in 8 of 10 years; +3.3 on val). Even this did not beat the universe at 12 months.
- **Choices:** default weights Dilution 40, Expectations/Intact/Cheap/Quality 15 each; Discover excludes the most volatile fifth of punished names and acquisition-distorted names (Watchlist shows them with a label). No disconnect measure in the index; the market/industry/company split of each fall is shown on the stock page as context. Insider buying stays a bonus. To be confirmed once on the 2024–2025 hold-out at the end of Phase 3, after delisted companies are added.
- **Honest status:** on today's evidence the screen finds candidates no better than the tech universe on average, with fewer big losers. Above-market returns are not demonstrated.

## D-055 · Phase 3 study, rounds 3–4 (delisted companies included): D-054 confirmed; no edge over the tech universe shown
- **Date:** 2026-12-21
- **Decided by:** Claude (D-051), from R3a/R3b/R3c and R4 (research/3.5). Panel now includes 331 companies that stopped trading (a quarter of eligible 2012–2021 stock-months); exit penalty 0/−30/−100% made no material difference (bankruptcies are rare among eligible names; most exits were takeovers).
- **What held or strengthened:** punished names trail the rest (−3.6 points dev, t −1.95; −10.6 val) and deeper falls do worse (t −2.41); Dilution is the most consistent signal (rank correlation +0.107, t 2.11 / +0.077); 3-month volatility separates the left tail (t −2.43); "price fell further than the business" predicts worse returns (t −2.95); the D-054 default beats the round-1 index (+2.6 points a year dev, t 3.71, 8 of 10 years; +4.5 val) and has the fewest big losers.
- **What changed:** short listing history is now clearly worse (share losing > 30% vs SPY +18.7 points dev, t 5.2; +14.4 val) — label strengthened to a red label, to be tested as a Discover exclusion once redefined from listing age; extreme accruals no longer shows an effect (label only); the billings gap was a survivor effect; speed of decline passes on dev (t −2.79) — label candidate, tested with volatility next.
- **Company-specific part of the fall (pre-registered V7):** +0.043 (t 1.61) / +0.119 — below the bar; shown as an amber label ("large company-specific fall"); share losing > 30%: 35% vs 24% dev, 44% vs 34% val.
- **Verdict:** the D-054 default does not beat the equal-weight tech universe (12 months: −0.3 points dev, t −0.1; −3.1 val; 24 months +2.9 dev, −8.7 val). Removing the punished gate (R4: same index over all eligible names) is no better (−0.1 dev, −4.9 val). Above-market returns are not demonstrated with the measures testable on free history; Expectations (estimate revisions) could not be tested. Decision on what the screen promises goes to the user.

## D-056 · Discover focuses on companies worth $10B or more; one-time hold-out check
- **Date:** 2026-12-21
- **Decided by:** the user ("Yes, $10B and check"), on Claude's recommendation after test R5 (research/3.5/scripts/R5_largecap.py). This changes the agreed universe size for Discover (brief: "200+ names"); the full universe stays tracked.
- **Evidence (R5, delisted companies included):** among companies worth ≥ $10B, punished names beat other large caps (+4.3 points over 12 months, t 1.35; +11.6 over 24 months, t 2.12), the reverse of the full universe. The D-054 index on punished large caps (top 10; about 5 qualify a month in 2012–2021) beat the same-size universe by +5.0 points a year (t 2.86, 63% of monthly cohorts) in 2012–2021 and +4.6 in 2022–2023; 24 months +11.5 (t 3.05) and +11.6. Scoring all large caps without the punished gate showed no edge. $25B weaker (t 1.6); $50B too few names (≈ 3) and negative. Caveat: three floors were tried after earlier results were known, so the in-sample result is flattered; hence the hold-out check.
- **Choice:** Discover ranks only companies worth ≥ $10B that month (config `discover_market_cap_min_usd`), top 10; smaller companies remain in the data and Watchlist with the label "small cap: no historical edge". The screen promises a researched shortlist; outperformance is claimed only as far as the hold-out supports it. Estimate revisions (Expectations) are added from the live snapshots once they have history.
- **Locked hold-out specification (written before the hold-out is read):** signal months 2024-01 to 2025-11; universe = evaluate.eligible and market cap ≥ $10B that month; gate = excess decline ≤ −25% and all four historically computable components (Intact, Cheap, Quality, Dilution) present with financials ≤ 456 days old; exclude the most volatile fifth of that month's punished ≥ $10B names (63-day volatility) and acquisition-distorted names; rank by the D-054 index (config weights, Expectations dropped and renormalised); top 10, equal weight; exit penalty −30% for bankruptcies/unexplained delistings. Primary outcome: average 12-month return of monthly cohorts minus the equal-weight ≥ $10B universe; **pass if > 0 and more than half of cohorts beat it.** Secondary: vs SPY, vs the all-size universe, 24 months (2024 signal months only), share losing > 30% vs SPY. The hold-out covers about 2 years of overlapping cohorts: a pass is supporting evidence, not proof.

## D-057 · Hold-out result: the locked large-cap screen did not pass its pre-set rule
- **Date:** 2026-12-21
- **Result (2024-01 to 2025-11 signal months, 23 monthly cohorts of 10 names, delisted handling as in D-055):** 12-month return vs the equal-weight ≥ $10B universe averaged **+6.4 points**, but only **11 of 23 cohorts (48%) beat it** (median cohort −1.3 points), so the pre-set rule (> 0 *and* more than half) is **not met**. The gain came from cohorts formed Nov 2024 – Apr 2025 (+31 to +62 points, semiconductor-equipment rebound: LRCX +168%, AMAT +119%, TER +115%); mid-2025 cohorts lagged (to −36). Secondary: vs SPY +11.2 points, 70% of cohorts ahead; vs all-size universe +8.1; capped at +100% per stock +7.7 vs same-size; share of holdings losing > 30% vs SPY 31% (same-size universe 33%); 24 months (11 cohorts) +6.6 vs same-size, 64% ahead. Concentration: Adobe was held in 21 of 23 cohorts and lost 49% vs SPY.
- **Reading:** supportive on average, not consistent; two years of overlapping cohorts can't separate skill from one sector rebound. The hold-out is now used: no tuning on it (evaluate.final_check refuses other specifications). From here the clean test is live forward tracking from 2026-12-21.
- **Choices (Claude, D-051):** keep D-056 as the Discover setup (nothing else tested better); the site states plainly "historical tests: no consistent edge over large-cap tech; research shortlist, not a return forecast"; record each day's top 10 from the first live run and compare with the ≥ $10B universe; add a per-name concentration note when a stock has been in the top 10 for 6+ months.

## D-058 · Tournament round 1 result and the locked sealed-test specification
- **Date:** 2026-12-21
- **Decided by:** Claude (D-051), after four methodology teams (research/3.6/A–D, 219 rules), a statistical red team (RT1_stats.md) and a data/look-ahead audit (RT2_audit.md). The user asked (2026-12-21) to keep iterating until a high-confidence rule is found.
- **Findings:** the news-vs-no-news falls hypothesis (Chan 2003) was rejected (no-news falls did slightly worse); "improving fundamentals while punished" and "cheap vs own history" failed validation or the audit; insider net buying fell below the bar once Form 4 duplicates were cleaned. One rule survived every attack: **A42 "punished large cap in an earnings dip, not diluting"**: dev 2012–21 +13.7 points a year vs same-month same-size peers (t 2.68, 8/10 years, 39 companies, precision 0.58, share losing > 30% vs SPY 7% vs 17%); val 2022–23 +11.6 (2/2 years, precision 0.51). It beats the BASE gate (punished, ≥ $10B, low dilution) by +8.2 points (t 2.06), also within cyclical and non-cyclical industries, and under a permutation within BASE cells (search-adjusted p 0.017). Weak spots: judged against the best of 219 tries from scratch it is not significant (p 0.32–0.63); industry-adjusted benchmark t 1.05; val precision ~51%; 24-month val median −19.5. No look-ahead found; all 459 events re-derived from SEC filings. Reading: large companies at a temporary earnings low get oversold — the market extrapolates a dip.
- **Data fix:** the market-cap guard now uses only past months (RT-audit found a centred window); A42 unchanged (278 events, +13.7, t 2.68).
- **Locked sealed-test specification** (US non-tech panel, research/3.6_tournament_protocol.md; signal months 2012-01 to 2025-11; opened once via evaluate.sealed_check with this text; companies that stopped trading are added before opening):
  - *Eligible:* 12-month peak market cap ≥ $2B, market cap at the month-end ≥ $1B, 63-day average dollar volume ≥ $10M, ≥ 365 days of prices. *Punished:* excess decline since the 12-month high ≤ −25% (Blume beta, 104 weeks). *Large:* market cap ≥ $10B. *Low dilution:* d_dil_1y ≤ 2% (quality.dilution, SEC as filed; missing = not flagged).
  - **BASE (control)** = eligible & punished & large & low dilution.
  - **A42 (primary)** = BASE & latest quarter's diluted EPS (first-filing values; quarter filed by the month-end and ending within 200 days; Q4 = FY − 9M when no 3-month value; tag order EarningsPerShareDiluted, BasicAndDiluted, Basic, IFRS diluted, IFRS basic-and-diluted) below the same quarter a year earlier; prior 0 or missing = not flagged (code: research/3.6/scripts/A_sue.py).
  - *Scoring:* harness.assess — each flagged company-month's 12-month return vs SPY minus the equal-weight average of eligible non-tech companies in the same month and size bucket; exit rule of the 3.5 protocol.
  - **Pass (A42):** excess > 0 with yearly t ≥ 2 and precision > 52% at 12 months; 24 months same sign; and A42 beats the BASE rows it does not flag (same month and size) on average. BASE is reported as the control. The insider rule (C25) is not sent: low confidence, fails search adjustment and within-industry tests.

## D-059 · Sealed non-tech test: the earnings-dip rule failed
- **Date:** 2026-12-21
- **Test:** the D-058 locked specification, opened once on 1,850 US non-tech companies (incl. 61 large ones that stopped trading), signal months 2012-01 to 2025-11, same-month same-size benchmark.
- **Result:** A42 −2.8 points a year at 12 months (t −1.35, positive in 4 of 14 years, precision 0.44; 3,172 events, 321 companies); 24 months −4.6. It did not beat the BASE rows it doesn't flag (+0.7, t 0.42). BASE itself −3.2 (t −1.46). Without companies that stopped trading −2.5; 2012–2021 −2.5; 2022–2025 −3.6; no sector clearly positive (best: Energy +1.7, t 0.94). **Fail** on every pre-set criterion.
- **Reading:** "punished large caps rebound" and "earnings-dip large caps rebound" did not carry outside tech. The tech result was either specific to tech's 2012–2023 growth decade or the product of the ~400-rule search; the data can't tell which. Both clean test sets (tech 2024–25, non-tech 2012–25) are now used; any further historical search has no untouched data left to confirm it.
- **Status of the live screen (unchanged until the user decides):** D-056 setup with honest labelling; no rule has earned "high confidence".

## D-060 · Live forward tracking of six pre-registered rules
- **Date:** 2026-12-21
- **Decision:** How to get trustworthy evidence now that both untouched historical test sets are used (D-057, D-059).
- **Options considered:** (A) record each rule's picks every month-end before their returns exist, and score them as time passes (free, slow, can't be curve-fitted); (B) buy analyst-estimate history to test the "price fell, estimates held" idea directly (costs money); (C) keep searching the same history (rejected: nothing clean left to confirm a find).
- **Choice:** (A), chosen by the user on 2026-12-21.
- **Rules (frozen; changing one means a new name and a new start date):**
  - `discover_top10`: the live D-056 Discover screen.
  - `punished_large`: every company ≥ $10B passing the punished gate (control).
  - `earnings_dip`: A42 (D-058); kept so the live record can confirm or bury it.
  - `shrinking_shares`: punished_large with fewer shares than a year earlier.
  - `estimates_holding`: punished_large with the next-fiscal-year EPS estimate at or above its level 90 days earlier (Yahoo snapshot on this Mac). The user's core thesis; free data has no history to test it any other way.
  - `insider_buying`: punished_large with an officer or director open-market purchase ≥ $25k in 6 months, routine buyers excluded (D-047). About 8.5 such names a month since 2020.
- **Benchmark:** equal-weight average of every eligible tech company ≥ $10B that month; SPY shown for context.
- **Pass rule (set before any live data):** "high confidence" needs ≥ 24 matured 12-month cohorts, mean excess ≥ +3 points, Newey-West t ≥ 2, ahead in ≥ 60% of cohorts, and the 24-month excess with the same sign. Interim readings (1, 3, 6 months) are descriptive only. The earliest possible verdict is late 2029; the first 12-month readings arrive from January 2028.
- **How:** pipeline/tracking.py runs after the daily estimate snapshot (launchd, this Mac). On the first weekday after a month-end it records that cohort with every input cut at the month-end (same panel code as the history tests; SEC figures and Form 4s filed by that date; estimate snapshot ≤ 5 days old), then rescores all cohorts. Public files in data/tracking/ hold symbols and our own scores only (D-032). Companies that stop trading: hold SPY from their last price; listed for manual review (bankruptcies take the −30% rule by hand).
- **Dry run:** the 2026-11-30 cohort was built on 2026-12-21, after the fact, to test the code. It is marked `late` and excluded from every statistic. The first real cohort is 2026-12-31.
- **Limits:** the candidate list is that day's Yahoo screen, so a company delisted between the month-end and the run is missed; insider purchases come from SEC quarterly data sets plus Form 4 filings read only for punished companies ≥ $10B; overlapping monthly cohorts mean 24 cohorts carry roughly the information of 2–3 independent years.
- **Build check (2026-12-21):** the live builder rebuilt 2026-11-30 and matched the history panel exactly for all 312 companies in both (market cap, punished measure, beta, dilution, margins, quality, liquidity: 100% within 0.1%); the only difference is 3 companies newly in today's candidate list (ASTS, ONDS, QUBT). Rule sets matched (punished large 73/73 plus ASTS; shrinking shares 38/38). One return recomputed by hand from Yahoo matched to 4 decimals. One change from the history code: each company counts once (its most-traded share class; GOOG/GOOGL had counted twice).
