# Daily-refreshed signals vs the monthly suite

- Date: 2026-12-24
- Author: investment-researcher
- Question: should the signals refresh daily (trend on every close, each macro vote on its release day,
  FCI using the latest data) instead of once a month?
- **Verdict: reject.** Daily refresh does not beat the monthly suite v2 in any version tested. It trades 2-4
  times as often. Keep the monthly signal, and act on it soon after month end (see the
  execution-timing section of `2026-12-24-attribution-and-main-street-meter.md`).

Code: `research/scripts/2026-12-24-daily-signals/` (`daily.py`, `hybrid.py`, CSVs). Daily Nasdaq-100,
1987-2026; signals computed at the close of day D, traded at the close of D+1; 0.10% per side.

## How the daily version works
- FCI: the same 3-month average of the restrictive count as Paulsen's chart 1 (and as the monthly
  build): mean(count at the end of t-2, end of t-1, latest count). Yields update daily; oil ~5th, wages
  ~7th, deficit ~12th, CPI ~13th, real M2 ~26th of the next month (typical release days). At each month end
  it equals the monthly FCI.
- Real rate: daily fed funds minus core CPI y/y (from its release day). NFCI: from its Wednesday release.
  Curve: daily 10y minus 3-month bill. Vol scaler: 21-day realised vol.
- Trend: daily close vs the 10-month average of month-end closes, or vs the 200-day average; bands of
  0-3% (switch only outside the band).

## Results, NDX 1987-2026 (all on daily paths, so drawdowns include intramonth moves)

| Rule | CAGR | Sharpe | Worst DD | Trades a year |
|---|---|---|---|---|
| **Monthly suite v2 (built)** | **12.3%** | **0.70** | **-31%** | **3.1** |
| Daily suite v2 (10m MA, no band) | 11.4% | 0.65 | -38% | 11.8 |
| Daily suite v2 (10m MA, 2% band) | 11.5% | 0.65 | -36% | 8.5 |
| Daily suite v2 (200-day, 3% band) | 11.7% | 0.67 | -36% | 8.1 |
| Monthly suite v2, trend may exit any day, re-enter at month end | 11.8% | 0.68 | -31% | 3.8 |
| Same, 2% band, re-enter daily | 12.1% | 0.68 | -33% | 3.9 |
| Monthly live rule (built) | 11.8% | 0.65 | -31% | 1.8 |
| Daily live rule (10m MA, 1% band) | 12.0% | 0.64 | -23% | 3.4 |
| Live rule, trend exit 2% band, re-enter daily | 12.6% | 0.67 | -26% | 2.3 |

- Daily suites lose in both NDX periods (1987-2004: Sharpe 0.53-0.58 vs 0.61; 2005-26: 0.74-0.78 vs 0.80).
  The 21-day vol scaler and daily votes whipsaw; drawdowns get deeper because exposure is restored on
  short calm spells inside bear markets (2000-02).
- A fast trend exit helps the all-or-nothing live rule's drawdown (-23% to -26% vs -31%) but not its
  Sharpe in 1987-2004; inside the suite it adds nothing, because the vol scaler already cuts exposure when
  markets fall fast.
- Unseen check, Composite 1972-86, trend alone: daily 10m MA 0.46 / -21% / 3.8 trades vs monthly 0.35 /
  -26% / 1.5 trades. Daily trend on its own looks better there, but the edge disappears inside the suite.

## Implication
Keep the monthly suite v2. The real gain is acting promptly: the monthly signal is final a couple of
business days after month end, and trading on about the 3rd business day rather than the 20th recovers
about 0.5 points a year.
