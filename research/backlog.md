# Research backlog

Status: `todo` · `researching` · `adopt` (ready to implement) · `implemented` · `rejected`

Priorities reflect the 2026-12-16 baseline audit (`notes/2026-12-16-baseline-audit.md`).

| # | Idea | Why | Priority | Status | Note |
|---|---|---|---|---|---|
| 1 | Fix baseline integrity: release lags/ALFRED vintages, drop the forward-filled incomplete month, T-bill cash return, total-return NDX/QQQ, costs | Current backtest flatters the FCI and the dashboard shows a duplicated month as "latest" | P0 | adopt | baseline-audit |
| 2 | Quantify what FCI adds over 10MMA-only, after fix #1, with sub-periods and threshold sensitivity (5/6/7) | On cached data, FCI-only barely cuts drawdown (-68% vs -81%); combined vs trend-only trades CAGR for vol | P0 | todo | |
| 3 | Graduated exposure (core + tactical sleeve; 100/50/0 from FCI tiers × trend), using the unused "easy" threshold (2) | Fits a long-term holder; fewer whipsaw regrets than binary switching | P1 | todo | |
| 4 | Credit-spread overlay: HY OAS level / 6m change (BAMLH0A0HYM2) | Daily, market-priced, unrevised, historically leads equity drawdowns | P1 | todo | |
| 5 | Recession-risk overlay: initial claims YoY, Sahm real-time, 10y-3m curve | Biggest NDX drawdowns coincide with recessions; claims lead | P1 | todo | |
| 6 | Volatility targeting on realised NDX volatility | Strong academic evidence; independent of macro | P2 | todo | |
| 7 | Trend variants: 10MMA vs 12m momentum vs blend; faster exit, slower re-entry | Test trend-filter robustness, reduce whipsaws | P2 | todo | |
| 8 | Paulsen component weighting / which of the 8 carry signal | Some components may be noise or redundant (10y and 2y) | P2 | todo | |
| 9 | BYD position review: thesis, valuation, risks, hold/trim/exit, sizing, triggers | Position bought on a whim with no thesis | P0 | todo | |
| 10 | Account-level: QQQ vehicle and tax for a non-US holder (US estate tax, 30% dividend withholding vs Irish-domiciled UCITS Nasdaq-100 ETFs) | Can matter more than any timing signal | P2 | todo | |
