# Baseline audit: Paulsen FCI + 10MMA overlay on the Nasdaq-100

- Date: 2026-12-16
- Author: investment-researcher (initial setup)
- Backlog items: #1, #2
- Verdict: **adopt** the integrity fixes (#1): **implemented 2026-12-16** (see the addendum at the end). **needs-more-data** on whether the FCI adds value over the trend filter alone (#2).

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

**Current state for decisions:** superseded. See the addendum: on November 2026
data the model says defensive.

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

## Addendum, 2026-12-16: results after implementing #1

Implemented in the `insights/` package (`paulsenFCI.py` is now the entry point).
The build used real FRED data downloaded on 2026-12-16 through FRED's keyless CSV
endpoint.

### Extra bug found while implementing: the real-wage component never fired
`AHETPI` is **nominal** dollars per hour, not real. Nominal wages almost never fall
over 12 months, so `real_wage_lower` was 0 in **every month since 1980**. The "8
component" FCI was really a 7-component count. It is now deflated by CPI, and the
component is restrictive in about 43% of months.

The fix adds about 0.4 to the FCI on average, so **the threshold of 6 is now
effectively stricter than before**. Re-examining the threshold belongs to item #2.

### Backtest, Nov-1986 to Nov-2026 (481 months)
T-bill cash, 0.10% per switch, release-lagged, real wages, price-only NDX.

| Strategy | CAGR | Vol | Sharpe (xs T-bill) | Max DD | Time in mkt | Switches |
|---|---|---|---|---|---|---|
| Buy & hold NDX | 13.9% | 23.5% | 0.55 | -81% | 100% | 0 |
| 10MMA only | 12.1% | 17.1% | 0.58 | -29% | 74% | 67 |
| FCI < 6 only | 13.9% | 19.8% | 0.61 | -68% | 77% | 21 |
| FCI + 10MMA | 11.3% | 13.8% | 0.63 | -25% | 58% | 70 |

What each fix did to FCI + 10MMA (T-bills and costs included in every row):

| Variant | FCI Sep / Oct / Nov 2026 | CAGR | Max DD | Sharpe |
|---|---|---|---|---|
| No lags, nominal wage (old logic) | 5.00 / 5.33 / n/a | 11.8% | -25% | 0.64 |
| Release lags only | 5.33 / 5.33 / 5.33 | 11.8% | -25% | 0.63 |
| Real wage only | 5.67 / 6.00 / n/a | 11.2% | -25% | 0.62 |
| Both (now live) | 6.00 / 6.00 / 6.00 | 11.3% | -25% | 0.63 |

Threshold sensitivity, both fixes (CAGR / max DD / Sharpe / time in market):
- 5: FCI-only 10.9% / -68% / 0.48 / 65%. FCI + 10MMA 9.4% / -25% / 0.53 / 48%.
- 6: FCI-only 13.9% / -68% / 0.61 / 77%. FCI + 10MMA 11.3% / -25% / 0.63 / 58%.
- 7: FCI-only 14.5% / -80% / 0.60 / 90%. FCI + 10MMA 13.0% / -25% / 0.67 / 69%.

Sub-periods (CAGR / max DD):
- 1986–2004: buy & hold 14.2% / -81%, 10MMA 15.2% / -29%, FCI + 10MMA 12.8% / -24%.
- 2005–2026: buy & hold 13.7% / -50%, 10MMA 9.5% / -25%, FCI + 10MMA 10.2% / -25%.

Reading:
- The release-lag fix turned out to matter little to the backtest. Moving the
  monthly macro inputs by one month barely changes a 12-month-change signal.
- **The trend filter carries the drawdown protection.** The FCI changes risk-adjusted
  returns at the margin. Since 2005 both overlays gave up about 3.5–4%/yr against
  buy-and-hold for halving the drawdown. That is a high price for a long-term
  holder, which supports graduated exposure (#3) over binary switching.
- A threshold of 7 looks better than 6 after the wage fix, but that is an in-sample
  observation. Do not change it without the out-of-sample work in #2.

### Signal state, November 2026 data (for December positioning)
- NDX closed November at 27,065, **below** its 10MMA (28,035). The trend filter is off.
- FCI 3m average **6.00**, exactly at the threshold, and the monthly count has been 6
  for five months. The FCI filter is off. Restrictive components: 10y and 2y yields
  higher, curve flatter, oil higher, CPI inflation higher, real wages lower.
- **Model: Cash / defensive.** Note that the FCI half of the call depends on the
  real-wage fix and sits on the threshold. The trend break alone also gives
  defensive under the current rule.

## Sources
- Repo code `paulsenFCI.py`; cached outputs in `docs/data/` (generated 2026-11-20).
- Release timing: BLS CPI schedule, Federal Reserve H.6 (M2), Treasury Monthly
  Statement schedule. Exact lags should be confirmed against the current calendars
  when implementing.
