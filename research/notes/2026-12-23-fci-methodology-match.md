# FCI methodology matched to Paulsen's published method

- Date: 2026-12-23
- Verdict: **adopt** (methodology alignment; the live rule is unchanged)
- Source: Jim Paulsen, "A New 'Leading' U.S. Financial Conditions Gauge", Paulsen Perspectives, 21 Sep 2026
- Scripts: `research/scripts/2026-12-23-fci-methodology/` (`run.py`, `suite.py`)

## What the article specifies

Eight components, each counted as contractionary from its change over the previous 12 months,
then a 3-month moving average of the count. Quartile breakpoints since 1970 are 2 and 6.

| Component | Contractionary when | Repo before | Repo now |
|---|---|---|---|
| 10y Treasury yield | higher than 12m ago | same | same |
| 2y Treasury yield | higher than 12m ago | same (from 1976) | same; 1y yield before Jun-1976 |
| 10s less 2s curve | flatter than 12m ago | same | same; 10s less 1s before Jun-1976 |
| Fiscal juice: trailing 12m federal deficit | smaller than 12m ago | same (from 1981) | same; NIPA deficit (FGDEF) before 1981 |
| Real M2 annual growth | lower than 12m ago | same | same |
| Oil price | higher than 12m ago | same | same |
| Annual CPI inflation | higher than 12m ago | same | same |
| Real wage rate | lower than 12m ago | production-worker wage (AHETPI) / CPI | **all private employees (CES0500000003) / CPI** from 2007, AHETPI before |

The rules already matched. Two things differed: the wage series and the start date
(1983 here, 1970 in his charts).

## Which variant reproduces his numbers

The article gives three checkable readings for August 2026: 7 of 8 contractionary, only real M2
accommodative, 3-month average 6.333; and the chart peaks near 7.67 in mid-2026.

| Yields | Wage | Release lag | Jun-26 | Aug-26 count / 3m avg | Accommodative in Aug |
|---|---|---|---|---|---|
| month-end | AHETPI | none | 7.67 | 6 / 6.00 | M2, real wage |
| monthly avg | AHETPI | none | 7.33 | 6 / 6.33 | M2, real wage |
| monthly avg | all private | none | 7.33 | 7 / 6.67 | M2 |
| **month-end** | **all private** | **none** | **7.67** | **7 / 6.33** | **M2** |

Only month-end yields with the all-private wage match all three. With the repo's one-month release lag
the same readings appear one month later (Sep-26: 7 / 6.33), which is the point of the lag (rule 1).

History check against his charts 1 and 2: readings of 8 in 1973-74, 1979, 1995, 2005 and 2022; zeros in
1983, 2001-02, 2009, 2020-21 and late 2024; quartile breakpoints since 1970 of 2.00 and 6.00 (his: 2 and 6);
January 1970 at 7.0 falling to 1.0 by January 1971 (his: about 7.3 to 1). One visible gap: his chart holds
8 from about 1979 into 1980-81, ours drops to 5.7-7 from late 1979 as 2y yields and the NIPA deficit turn.
His pre-1981 fiscal and 2y sources are not stated, so that stretch cannot be matched exactly.

## Effect on the model

- 1983-2026 overlap: correlation 0.997, 483 of 528 months identical, same side of 6 in 99.6% of months.
- November 2026 reading: 6.33 (was 6.00). The signal is unchanged: restrictive, so the live rule holds cash.
- Backtest 1987-2026: live rule Sharpe 0.628 (was 0.626), suite v1 0.677 (was 0.676). Drawdowns unchanged.
- The append-only shadow log is untouched; rows from the next build use the new FCI.

## New evidence: the FCI on the unseen 1972-86 period

Before this change the FCI could not be computed before 1983, so the 1972-86 Nasdaq Composite test
ran without it. It now can. Sharpe / worst drawdown:

| Rule | COMP 1972-86 | NDX 1987-2004 | NDX 2005-26 |
|---|---|---|---|
| Buy and hold | 0.07 / -58% | 0.46 / -81% | 0.70 / -50% |
| Trend only | 0.33 / -23% | 0.58 / -29% | 0.61 / -25% |
| **Live rule: FCI AND trend** | **0.49 / -15%** | 0.56 / -24% | 0.72 / -25% |
| Suite v1 | 0.31 / -22% | 0.60 / -27% | 0.79 / -33% |

- The live rule beats trend alone in 2 of 3 periods, including the earliest, with the smallest drawdowns.
- Suite v1 now trails trend slightly in 1972-86 (0.31 vs 0.33; it was 0.35 without the FCI). The earlier
  claim that suite v1 is never worse than trend no longer holds.
- As a standalone vote the FCI still fails the protocol (2 of 6 checks: AUC 0.51 / 0.55, plateau yes,
  bootstrap 0.84 yes). Its value is as a veto alongside trend, not as a predictor of crashes on its own.

Caveats: Paulsen built the gauge with the 1970s in view, so 1972-86 is unseen by this repo, not by its
designer. The 1970s readings rest on two proxies (1y yield, NIPA deficit).

## Implementation (done in this change)

- `insights/config.py`: START_DATE 1967; new series `wage_all` (CES0500000003), `1y_trsy` (DGS1),
  `fed_deficit_nipa` (FGDEF, 4-month release lag).
- `insights/signals.py`: real-wage change from all-private wages where available; proxies fill the 2y,
  curve and fiscal changes only where the primary series has none.
- New chart `fci_history.png` (FCI since 1970 with recessions and the 2 / 6 lines), as in his chart 2.
- Tests for the wage preference and for proxies filling only missing history.
