# Batch 3: credit and banking stress, real policy rate, Chicago Fed NFCI

- Date: 2026-12-23
- Verdict: **needs-more-data** (no standalone vote adopted; a five-vote suite v2 candidate is proposed for shadow tracking)
- Scripts: `research/scripts/2026-12-23-stress-candidates/` (`run.py` standard harness, `suite_combo.py` suite tests)
- Builds on: `2026-12-23-fci-methodology-match.md` (FCI from 1970, so every test now includes the unseen 1972-86 period)

## Why

The FCI and trend miss three kinds of bear market: credit and banking crises (1998, 2007-09),
policy that is already tight but no longer tightening (1981-82), and sudden shocks (1987, 2020, 2025).
This batch tests free, long-history measures aimed at the first two.

## Candidates (vote 1 = risk-on; all release-lagged)

| # | Candidate | Data (from) | Rule (default; grid) |
|---|---|---|---|
| c1 | Real policy rate level | Fed funds minus core CPI y/y, CPI lag 1 (1958) | on when < 2% (1, 2, 3) |
| c2 | Real policy rate vs its own norm | same | on when ≤ its 60-month average (36, 60, 84) |
| c3 | Chicago Fed NFCI level | weekly, as published 5 days after each Friday (1971) | on when < 0 (-0.25, 0, 0.25) |
| c4 | NFCI trend | same | on when ≤ its 12-month average (6, 12, 18) |
| c5 | Adjusted NFCI level | same | on when < 0 |
| c6 | NFCI credit subindex trend | same | on when ≤ its 12-month average |
| c7 | Default spread Baa-Aaa trend | Moody's, monthly average (1919) | on when ≤ its 12-month average |
| c8 | Bank lending standards (SLOOS C&I) | quarterly survey, lag 2 (1990) | on when net tightening < 20% (10, 20, 30) |
| c9 | Excess bond premium level | Fed (Gilchrist-Zakrajsek), lag 1 (1973) | on when < 0.25 (0, 0.25, 0.5) |
| c10 | Excess bond premium trend | same | on when ≤ its 12-month average |

## Standalone results (standard harness, 6 checks)

| Candidate | AUC NDX / COMP | dSharpe with trend: 72-86 / 87-04 / 05-26 | Plateau | Boot P | Checks |
|---|---|---|---|---|---|
| c1 Real rate level | 0.62 / 0.62 | **+0.19** / -0.07 / +0.09 | 3/3 | 0.88 | 4 |
| c2 Real rate vs norm | 0.61 / 0.67 | +0.25 / -0.10 / -0.01 | 3/3 | 0.75 | 3 |
| c3 NFCI level | 0.54 / 0.60 | -0.04 / -0.07 / +0.14 | 3/3 | 0.61 | 1 |
| c4 NFCI trend | 0.55 / 0.58 | +0.07 / -0.22 / +0.18 | 1/3 | 0.61 | 2 |
| c5 ANFCI level | 0.58 / 0.59 | -0.18 / -0.03 / +0.12 | 1/3 | 0.54 | 1 |
| c6 NFCI credit trend | 0.55 / 0.57 | +0.01 / -0.13 / +0.11 | 1/3 | 0.58 | 2 |
| c7 Baa-Aaa trend | 0.55 / 0.51 | -0.26 / -0.01 / +0.06 | 0/3 | 0.24 | 1 |
| c8 SLOOS | 0.54 / 0.55 | n/a / +0.13 / +0.05 | 3/3 | 0.80 | 4 |
| c9 EBP level | 0.61 / 0.57 | -0.11 / +0.08 / +0.09 | 3/3 | 0.83 | **5** |
| c10 EBP trend | 0.52 / 0.54 | +0.01 / -0.07 / +0.10 | 2/3 | 0.61 | 2 |

No candidate passes all six. The best standalone are the EBP level (5 of 6; it fails only the unseen
1972-86 period) and the real rate level (4 of 6; strong on 1972-86, weak in 1987-2004).
As a third veto in the live rule (FCI AND trend AND candidate), every candidate makes things worse:
too much time in cash.

## Which crashes they flag (off at the peak month or within 3 months after it)

| Peak | Fall | FCI | Trend | Real rate | NFCI | EBP |
|---|---|---|---|---|---|---|
| 1973-01 | -60% | on | off | off | off | on |
| 1981-05 | -29% | **on** | off | off | off | off |
| 1983-06 | -32% | on | on | off | on | on |
| 1987-08 | -36% | off | off | off | off | on |
| 1998-07 | -30% | **on** | off | off | off | on |
| 2007-10 | -56% | **on** | off | off | off | off |
| 2020-02 | -30% | **on** | off | on | off | on |
| 2024-12 | -24% | **on** | off | on | on | on |

The NFCI flags 3 of the 5 crashes the FCI missed (1981, 1998, 2008, and 2020 within the month); the EBP
flags 1981 and 2008. The real rate level is "off" for long stretches (1981-2000, 2006-07, 2023-24): it
works as a regime gauge that lowers exposure while real rates are high, not as a timing signal.
Nothing flags the 2025 tariff shock.

## In the suite: suite v1 plus the new votes

Suite v1 = mean(FCI, trend, curve) x volatility scaler, rounded to 10%. Sharpe / worst drawdown,
same months for every row (EBP limits COMP to 1973+):

| Suite | COMP 1973-86 | NDX 1987-2004 | NDX 2005-26 |
|---|---|---|---|
| Suite v1 | 0.31 / -22% | 0.60 / -27% | 0.80 / -33% |
| + real rate | 0.43 / -15% | 0.58 / -26% | 0.80 / -34% |
| + NFCI | 0.34 / -20% | 0.60 / -34% | 0.84 / -25% |
| **+ real rate + NFCI** | **0.39 / -15%** | **0.62 / -30%** | **0.82 / -26%** |
| + real rate + EBP | 0.34 / -17% | 0.63 / -22% | 0.81 / -27% |
| + real rate + NFCI + EBP | 0.30 / -17% | 0.59 / -27% | 0.83 / -22% |

- **Real rate + NFCI** improves Sharpe in all three periods. All 9 threshold pairs (real rate 1/2/3%,
  NFCI -0.25/0/0.25) improve it in all three periods: a plateau. Bootstrap P(better than suite v1):
  0.91 (1973-86), 0.88 (NDX 1987-2026), 0.86 (COMP 1973-2026).
- **Real rate + EBP** is about as good (bootstrap 0.74 / 0.96 / 0.94) and lowers the worst drawdown in
  all three periods. The two credit measures are close substitutes; adding both does not help.
- Average exposure falls from about 67% to 58% in 1987-2004, and CAGR is 0.4-0.8 points lower there.
  Part of the gain is simply holding less.

## Caveats

- **Look-ahead in the NFCI and EBP.** Both are estimated on the full sample and revised every
  release, so today's history is not what was known at the time. The NFCI threshold (0) is its
  full-sample average by construction. ALFRED vintages (from about 2011) would allow a check but its
  host is not reachable here. The threshold plateau eases the concern but does not remove it.
  The forward shadow record is the real test.
- Core CPI is current vintage (revisions are small).
- About 15 crashes decide all of this.

## Proposal

Shadow-track **suite v2 = mean(FCI, trend, curve, real rate < 2%, NFCI < 0) x volatility scaler**,
rounded to 10%, alongside suite v1. Keep the EBP as the reserve credit vote, and test the Paulsen
valuation trio (backlog #25) against this suite rather than suite v1.

Current reading (November data): FCI off, trend off, curve on, real rate on (1.0%), NFCI on (-0.43),
EBP on (-0.07). Suite v2 = 3/5 x 0.42 = about 30%, against 10% for suite v1. Credit and real rates are
not confirming stress, which fits the tightening-type episode the FCI describes.

## Addendum: suite v1 vs suite v2 side by side (`compare_v1_v2.py`)

| NDX 1987-2026 | CAGR | Vol | Sharpe | Worst DD | Avg exposure | Changes |
|---|---|---|---|---|---|---|
| Buy and hold | 14.1% | 23.5% | 0.56 | -81% | 100% | 0 |
| Live rule | 11.4% | 13.9% | 0.63 | -25% | 58% | 70 |
| Suite v1 | 12.7% | 14.5% | 0.69 | -33% | 71% | 238 |
| Suite v2 | 12.6% | 13.5% | 0.73 | -30% | 69% | 239 |

Suite v2 loses less than suite v1 in 10 of 14 crashes since 1972 (biggest gains 1973, 1981, 1987, 1989);
it loses more in 2018 and 2022, when credit and real rates stayed calm while rates rose.
Calendar years 2015-2026: v2 is ahead of v1 in 9 of 12. Both trail buy-and-hold in strong years
(2019, 2020, 2023, 2024). Both changed position about 6 times a year.
