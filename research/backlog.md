# Research backlog

Status: `todo` · `researching` · `adopt` (ready to implement) · `implemented` · `rejected`

Priorities reflect the 2026-12-16 baseline audit (`notes/2026-12-16-baseline-audit.md`).

| # | Idea | Why | Priority | Status | Note |
|---|---|---|---|---|---|
| 1 | Fix baseline integrity: release lags/ALFRED vintages, drop the forward-filled incomplete month, T-bill cash return, total-return NDX/QQQ, costs | Current backtest flatters the FCI and the dashboard shows a duplicated month as "latest" | P0 | implemented | baseline-audit |
| 2 | Quantify what FCI adds over 10MMA-only: drawdown/vol prediction, parameter grid, sub-periods, bootstrap | Done: no general drawdown/vol skill (AUC ~0.5); catches tightening-driven bears only; AND vs trend-only not significant; keep live rule unchanged | P0 | done | fci-robustness |
| 3 | Graduated exposure (core + tactical sleeve; 100/50/0 from FCI tiers × trend), using the unused "easy" threshold (2) | Fits a long-term holder; fewer whipsaw regrets than binary switching | P1 | rejected 2026-12-23 (100/50/0 and both-off variants fail 1972-86 and lose drawdown protection) | graduated-rules |
| 4 | Credit-spread vote (BAA10Y; HY OAS history not on FRED) | Done: spread ≤ 12m MA covers 8/9 peaks, uncorrelated with FCI, improves 3-vote mean 1987-2026, but fails unseen 1972-86 and is sensitive to measurement → not adopted | P0 | needs-more-data | credit-spreads |
| 5 | Recession/labour vote: initial claims YoY, Sahm real-time, 10y-3m curve | Covers FCI blind spot: 1990, 2001, 2008 recessions | P0 | todo | |
| 6 | Volatility targeting on realised NDX volatility | Only family with real skill on forward vol (trailing-vol AUC 0.61-0.70; FCI adds nothing) | P1 | todo | |
| 7 | Trend variants: 10MMA vs 12m momentum vs blend; faster exit, slower re-entry | MA8 vs MA10 gap (2000-03 whipsaws) shows trend fragility; simple MA ensemble did not help | P2 | todo | |
| 8 | Paulsen component weighting (note: the real-wage component was dead until 2026-12-16) / which of the 8 carry signal | Some components may be noise or redundant (10y and 2y) | P2 | todo | |
| 9 | BYD position review: thesis, valuation, risks, hold/trim/exit, sizing, triggers | Position bought on a whim with no thesis | P0 | todo | |
| 10 | Account-level: QQQ vehicle and tax for a non-US holder (US estate tax, 30% dividend withholding vs Irish-domiciled UCITS Nasdaq-100 ETFs) | Can matter more than any timing signal | P2 | todo | |
| 11 | Votes framework: registry of {0,1} votes, composite exposure = floor + (1-floor) x mean(votes), per-vote diagnostics, episode-coverage matrix | Makes adding indicators a small, testable change; spec in fci-robustness note | P0 | implemented (as part of #15) | fci-robustness |
| 12 | Excess bond premium (Gilchrist-Zakrajšek, Fed, monthly from 1973) as the credit vote | Done 2026-12-23: level < 0.25 passes 5/6 (fails 1972-86); reserve credit vote | P1 | done (candidate) | stress-candidates |
| 13 | Display-only credit panel on the dashboard (BAA10Y vs 12m MA) | Context for decisions; not in the model | P2 | spec ready (optional) | credit-spreads |
| 14 | Indicator suite programme: batch 1 (momentum, vol targeting, unemployment, claims, Sahm, curve, credit, FCI) | Done: none adopted; vol targeting and curve are candidates; suite v1 proposed for shadow tracking | P0 | done | indicator-suite-batch1 |
| 15 | Votes framework + shadow suites + append-only shadow log (extends #11) | Implemented 2026-12-16: insights/votes.py, Suite monitor card, docs/data/shadow_log.csv (starts at first workflow run after merge) | P0 | implemented | indicator-suite-batch1 |
| 16 | Risk-off destination | Owner decision 2026-12-16: risk-off money sits in the brokerage's high-interest cash account (modelled as T-bills, TB3MS). Bonds/gold rotation not pursued | – | closed (owner preference) | raam-ranked-momentum |
| 17 | Batch 2: vol-targeting design (1m vs 3m window, 10% rounding, as multiplier) | Best drawdown predictor so far; turnover high | P1 | todo | |
| 18 | Batch 2: valuation for core-floor sizing (CAPE / earnings yield vs T-bills) | Done 2026-12-17: Paulsen trio + CAPE tested real-time; no standalone timing value; trio as 4th suite vote is a candidate (suite v2 shadow) | P1 | done (candidate) | valuation-and-dual-momentum |
| 19 | Batch 2: dollar trend, Fed funds direction, breadth (if data) | Diversify families | P2 | todo | |
| 20 | Validate RAAM ranked ETF rotation (Giordano 2018) | Done: claims not reproducible; post-publication Sharpe 0.22 vs QQQ 0.80 → rejected | P1 | rejected | raam-ranked-momentum |
| 21 | Platform cost analysis: Syfe vs FSMOne | Done: QQQ overlay/suite <0.25%/yr on both, Syfe cheapest; UCITS route mainly for US estate-tax exposure >USD 60k | P1 | done | platform-costs-syfe-fsmone |
| 22 | Smart Money Index (Elgin/Hays): feasibility + test | Done: true SMI needs paid intraday history (free ≤ 2 yrs); daily proxy 2/6 checks, source-fragile, no gain in suite v1 (boot P 0.48) | P1 | rejected | smart-money-index |
| 23 | VWRA tactical model and second dashboard | Done: 10m trend on MSCI ACWI adopted as VWRA rule; QQQ suite does not beat trend on global equities (shadow only); page docs/vwra.html | P1 | dropped 2026-12-24 (owner trades Nasdaq only; code removed, never published) | vwra-tactical-model |
| 24 | Dual momentum (US vs ex-US vs cash) for the global core | Done: wins only 1988-2004; loses to trend elsewhere and in the ETF test → rejected | P1 | rejected | valuation-and-dual-momentum |
| 25 | Suite v2 shadow: mean(FCI, trend, curve, trio) x vol; long-horizon valuation panel on both pages | Awaiting owner approval | P1 | spec ready | valuation-and-dual-momentum |
| 26 | Batch 3: real policy rate, Chicago Fed NFCI, credit/banking stress (EBP, Baa-Aaa, SLOOS) | Done 2026-12-23: none adopted standalone; suite v1 + real rate + NFCI improves Sharpe in all 3 periods, threshold plateau, boot 0.86-0.91 → suite v2 candidate | P1 | implemented 2026-12-24 as suite v2 shadow (families, thirds, vol scaler) | stress-candidates |
| 27 | Main Street Meter (Paulsen: confidence / unemployment) | Done 2026-12-24: reproduces his quintiles; real-time effect is mainly 3-year; fails as overlay (1/6) → add to the long-horizon context panel with #25 | P2 | rejected as overlay | attribution-and-main-street-meter |
