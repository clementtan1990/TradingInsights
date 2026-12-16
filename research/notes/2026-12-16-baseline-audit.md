# Baseline audit: Paulsen FCI + 10MMA overlay on the Nasdaq-100

- Date: 2026-12-16
- Author: investment-researcher (initial setup)
- Backlog items: #1, #2
- Verdict: **adopt** the integrity fixes (#1). **needs-more-data** on whether FCI adds value over the trend filter alone (#2).

## Question
Can the current dashboard be trusted to back QQQ exposure decisions, and where are
the biggest improvement opportunities?

## Findings

### 1. The "latest month" on the dashboard is a forward-filled duplicate (bug)
`load_raw_data()` calls `raw.ffill()`. The workflow runs on the 20th, before
month-end, so the current month has no data yet and every series is copied from
the previous month. In the cached data, the row for **2026-11 is identical to
2026-10 in all 10 columns**. Effects:
- The dashboard shows "Latest data month 2026-11-01" and "FCI 5.00". The real latest
  reading is **October, FCI 5.33**. The 5.00 is the average of Sep, Oct and Oct again.
- The 10MMA includes a duplicated price, and the backtest books a 0% Nasdaq return
  for a month that has not happened.

### 2. Look-ahead from publication lags
Signals at month-end *t* trade in *t+1*, but the macro inputs for *t* are not
published at month-end: CPI arrives about 2 weeks later, real M2 about 4 weeks,
Treasury Monthly Statement about 8 business days, real wages with the jobs report.
M2 and wages are also revised later. The backtest therefore trades on data that did
not exist yet, which flatters the FCI. Fix: shift each series by its release lag (or
use ALFRED vintages) so the signal used for month *t+1* only contains data public by
the last trading day of *t*.

### 3. Cash earns 0% and returns are price-only
The strategy is out of the market about 36% of the time. Since 1986, T-bills earned
several percent in many of those years, so 0% understates the strategy. NASDAQ100 on
FRED is a price index, which understates buy-and-hold by the dividend yield. Both
should be fixed before comparing.

### 4. Does the FCI add anything over the trend filter? (cached data, before fixes)
Nov-1986 to Oct-2026, 480 months, cash at 0%, no costs, with look-ahead still present:

| Strategy | CAGR | Vol | Max DD | Time in market |
|---|---|---|---|---|
| Buy & hold NDX (price) | 14.1% | 23.5% | -81% | 100% |
| FCI < 6 only | 14.2% | 20.3% | -68% | 84% |
| 10MMA only | 11.6% | 17.2% | -34% | 74% |
| FCI < 6 AND 10MMA (current) | 10.8% | 14.3% | -27% | 64% |

Reading:
- **The trend filter does most of the drawdown control.** FCI alone barely avoids
  the 2000–02 or 2008 crashes.
- The FCI conditioning trims vol and max drawdown further (-34% → -27%) for about
  0.8%/yr of CAGR. This is the version that should shrink once look-ahead (#2) is
  removed. It needs re-measuring.
- Both overlays give up about 2.5–3.3%/yr of CAGR against buy-and-hold before T-bill
  income. For a long-term holder that is expensive unless it is scaled rather than
  switched (see backlog #3).
- 75 switches in about 40 years is moderate. The number of independent risk-off
  episodes is small, so treat the threshold (6) as fitted in sample.

### 5. Smaller issues
- `FCI_LOWER = 2` is plotted but not used. It is a natural over-weight tier.
- The FCI quartile forward-return table supports the idea that a tight FCI means
  weak forward returns (12m average +5.9% in Q4 vs +18–25% elsewhere), but it uses
  full-sample quartiles (look-ahead) and overlapping windows, which overstate
  significance.
- Sharpe is not computed in excess of the risk-free rate.
- `datetime.utcnow()` is deprecated.

## Verdict and next step
1. **Implement #1 now** (spec below). It changes no model ideas, it only makes the
   evidence honest.
2. Rerun the comparison table after #1. Then decide whether the FCI stays as a
   switch, becomes an exposure tier (#3) or gets replaced or augmented by faster,
   unrevised market indicators such as credit spreads (#4) and claims (#5).

**Current state for decisions (October 2026 data):** FCI 5.33, falling from a
higher level, below the 6 threshold. The NDX is above its 10MMA. The model says
risk-on. This is consistent with **holding the full QQQ position**. No sell signal.

## Implementation spec (#1)
- **Incomplete month:** after downloading, drop any month whose period has not
  ended. Do not forward-fill a series past its last real observation (forward-filling
  inside the history for alignment is fine). Show the per-series last observation
  date on the dashboard.
- **Release lags (months to shift before use, conservative):** CPI 1, real M2 1,
  real wages 1, Treasury deficit 1, oil (monthly average WTISPLC) 1, Treasury yields
  0, NDX 0. Apply the lag in `build_paulsen_fci` before the 12-month diffs, so the
  signal for month *t* only contains data public by the end of month *t*. Keep a
  config dict `RELEASE_LAG_MONTHS`.
- **Cash:** add `TB3MS`. Monthly cash return = TB3MS / 100 / 12, applied when the
  position is 0 (and to the unused part for fractional positions).
- **Costs:** 0.10% per unit of position change.
- **Metrics:** Sharpe in excess of T-bills, plus time in market and switch count.
  Add a "10MMA only" strategy line to the equity, drawdown and metrics outputs.
- **Optional:** total-return proxy by adding an assumed dividend yield, or source QQQ
  adjusted closes. Document the choice.
- **Acceptance:** the last row of `strategy_panel.csv` is a completed month that
  differs from the previous row. A test shows that moving a CPI observation forward
  one month changes the signal no earlier than the lagged date. The metrics table has
  4 rows: buy-and-hold, 10MMA only, FCI only and FCI + 10MMA.

## Sources
- Repo code `paulsenFCI.py`; cached outputs in `docs/data/` (generated 2026-11-20).
- Release timing: BLS CPI schedule, Federal Reserve H.6 (M2), Treasury Monthly
  Statement schedule. Exact lags should be confirmed against the current calendars
  when implementing.
