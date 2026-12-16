# Credit spreads as a vote for QQQ exposure

- Date: 2026-12-16
- Author: investment-researcher
- Backlog item: #4
- Verdict: **needs-more-data. Do not add it to the live rule.** The best variant
  covers the FCI's blind spots and improves the graduated composite on 1987–2026, but
  it **fails out of sample** (1972–86), depends on how the spread is measured, and
  most of its gain comes after 2005. Show it on the dashboard as a display-only
  indicator, and retest it with a better credit measure (the excess bond premium).

Scripts: `research/scripts/2026-12-16-credit-spreads/`. Data: FRED, downloaded
2026-12-16. Builds on `2026-12-16-fci-robustness.md` (same sample, costs, T-bill cash
and episode list).

## Question
Can a credit-stress vote cover the drawdowns the FCI misses (1990, 1998, 2008, 2020,
2025) without giving back the return the FCI + trend rule already sacrifices?

## Mechanism
Credit investors price default risk and funding stress, and they often react before
equity investors. Widening spreads signal tighter financing for companies and
deteriorating growth. They are market-priced, available daily and never revised, so
there is no look-ahead problem. The catch is that wide spreads also mean high
expected returns. Once stress has peaked, a credit signal tends to keep you out of
the rebound.

## Data
- **ICE BofA high-yield OAS (`BAMLH0A0HYM2`) cannot be used.** Under ICE's licence,
  FRED now serves only the last 3 years (from Dec 2023).
- **Main series: Moody's Baa minus the 10y Treasury.**
  - `BAA10Y`, daily from 1986; signals use the month-end value.
  - `BAA − GS10`, monthly averages from 1953. Used for the pre-1986 test and as a
    robustness check.
- Release lag: 0. Both are market prices known at month end.
- Weaknesses: Baa is investment grade, so it is less sensitive than high yield, and
  Moody's long-maturity yields are duration-mismatched against the 10y Treasury.
- Equity: Nasdaq-100 from 1987 (main test). The Nasdaq Composite (`NASDAQCOM`) from
  1972 gives an **unseen 1972–86 period**.

## Method
Vote = 1 (credit OK) or 0 (credit stress). Candidate definitions, all with round
parameters:
- **Change:** spread change over 3, 6 or 12 months ≤ threshold (0, 0.25 or 0.5pp).
- **Trend:** spread ≤ its 3, 6, 9, 12 or 18-month moving average (+ 0, 0.25 or 0.5pp).

Combinations tested:
- credit only;
- credit AND trend;
- added to the live rule (all-3 AND);
- **3-vote mean**, exposure = (FCI vote + trend vote + credit vote) / 3;
- 2 of 3.

Benchmarks: trend only, the live AND rule and the 2-vote mean. Costs 0.10% per unit of
turnover, cash earns T-bills.

## Results

### 1. Prediction (AUC for a drawdown of 20% or more in the next 12 months; 0.5 = coin flip)
| Signal | 1987–2026 | 1987–2004 | 2005–2026 |
|---|---|---|---|
| FCI | 0.45 | 0.44 | 0.46 |
| NDX < 10MMA | 0.55 | 0.58 | 0.51 |
| Trailing 3m vol | 0.61 | 0.68 | 0.57 |
| Spread 6m change | 0.56 | 0.54 | 0.59 |
| Spread vs 12m MA | 0.57 | 0.58 | 0.57 |
| Spread level | 0.45 | 0.64 | **0.30** |

Credit *changes* have modest, stable skill, better than the FCI. The spread *level*
is unstable: after 2005, high spreads came *after* the crashes. Credit adds nothing
to forward volatility beyond trailing volatility (R² stays at 0.42).

The credit vote is nearly **uncorrelated with the FCI vote (−0.06)** and moderately
correlated with trend (0.28–0.30). That is the right profile for a complementary vote.

### 2. Forward outcomes are not monotonic in spread changes
Nasdaq-100, 1987–2026, grouped by the change in the Baa–10y spread over the past 6
months:

| Past 6 months | Months | Fwd 3m | Fwd 12m | P(12m DD ≥ 20%) |
|---|---|---|---|---|
| Tightening | 269 | +4.3% | +17.9% | 26% |
| Widening ≤ 0.5pp | 161 | +2.0% | +13.2% | **39%** |
| Widening > 0.5pp | 49 | **+9.0%** | **+27.9%** | 22% |

Mild widening is the danger zone. Large widening has usually marked capitulation
and come before strong returns. That held in 1972–86 (+26%) and 1987–2004 (+45%) but
**not after 2005** (+15%, and 38% drawdown risk, because of 2008). So a simple
"widening means sell" rule exits early and then misses the rebound. A change-based
vote stays off for about 6 months after the trough.

### 3. Backtests, Nasdaq-100, Jul 1987 to Nov 2026, month-end `BAA10Y`
| Rule | CAGR | Sharpe | Max DD | Avg exposure | Sharpe 87–04 | Sharpe 05–26 |
|---|---|---|---|---|---|---|
| Trend only | 11.9% | 0.57 | -29% | 74% | 0.56 | 0.61 |
| Live: FCI AND trend | 11.1% | 0.62 | -25% | 58% | 0.53 | 0.71 |
| 2-vote mean (FCI, trend) | 13.1% | 0.65 | -46% | 75% | 0.53 | 0.82 |
| **3-vote mean, credit = spread ≤ 12m MA** | 12.8% | **0.71** | -40% | 68% | 0.58 | 0.89 |
| Live AND + credit (12m MA) | 9.8% | 0.73 | **-14%** | 34% | 0.58 | 0.88 |

Neighbourhood check (Sharpe):

| Credit definition | 3-vote mean | Live AND + credit |
|---|---|---|
| MA 6 / 9 / 12 / 18 | 0.62 / 0.67 / 0.71 / 0.69 | 0.58 / 0.65 / 0.73 / 0.55 |
| Change 3 / 6 / 12 months | 0.60 / 0.64 / 0.65 | 0.44 / 0.57 / 0.50 |

- The **3-vote mean with an MA-trend credit vote** sits on a plateau (MA 9–18). It
  beats the 2-vote mean in both sub-periods. In a block bootstrap against the 2-vote
  mean, the Sharpe gain has a 90% CI of [+0.03, +0.14] and P(better) = 99%. It also
  cuts the composite's max drawdown from -46% to -35–41%.
- **Live AND + credit** is a spike: only MA12 works. It is also very defensive (34%
  average exposure, 9.8% CAGR). Rejected.
- **Change-based votes** and **credit AND trend** are worse than trend alone in most
  variants. Rejected.

**Episode coverage (spread ≤ 12m MA vote):** credit was already "off" at the equity
peak in **8 of 9** large drawdowns. That includes all five the FCI missed (1990, 1998,
2008, 2020, 2025). The exception is 2022. Within the 3-vote mean it reduced the 2008
loss from -36% to -25% and the 1998 loss from -6% to -3%.

### 4. Where it fails
- **Unseen period, Nasdaq Composite 1972–86.** Only the monthly-average spread exists
  there. Mean(trend, credit MA12) had Sharpe 0.02 against **0.29 for trend alone**.
  Credit was badly wrong in the inflation and rate-volatility era, when spreads moved
  with rate volatility more than with credit risk.
- **Measurement sensitivity.** On 1987–2004, the same rule with the monthly-average
  spread *hurts* (Nasdaq Composite Sharpe 0.33 vs 0.40 for trend). With the month-end
  spread it helps slightly (0.42). A monthly average lags by about half a month, which
  matters at a crash's onset. Still, a result that flips on a measurement detail is
  fragile.
- **Most of the gain is after 2005.** On the Nasdaq Composite the improvement over
  trend is +0.11 Sharpe after 2005 and +0.02 for 1987–2004.

## Caveats
- About 9 drawdown episodes. The bootstrap treats months as exchangeable within
  24-month blocks, which overstates confidence when only a handful of events drive the
  result.
- Baa–Treasury is a blunt proxy. High yield or the excess bond premium could behave
  better or worse.
- Monthly signals.

## Verdict and next step
- **Not adopted into the rule.** It fails rule 4 (beat the simpler rule out of
  sample): it hurts in 1972–86, and its benefit depends on the measurement choice.
- **Keep it as a candidate vote.** The coverage evidence (8 of 9 peaks, uncorrelated
  with the FCI) is the strongest seen for any blind-spot cover so far.
- Next steps:
  1. **Retest with the Gilchrist–Zakrajšek excess bond premium** (Federal Reserve,
     monthly from 1973). It strips default risk out of spreads and has the best
     published record for predicting downturns. It needs `federalreserve.gov` to be
     reachable from the research environment.
  2. **Display-only on the dashboard (optional small spec below):** spread, 12m MA
     and the vote state, labelled "watch, not in model".
  3. Keep the planned **recession and labour vote (#5)** next. Recessions (1990,
     2001, 2008) are the other blind spot.

**Current reading (November 2026):** month-end `BAA10Y` is 1.58%, below its 12-month
average of 1.63%, so **the credit vote is on**. The spread level sits around the 22nd
percentile of the last 5 years (monthly average). Credit markets are *not* confirming stress. That fits the FCI
study's reading of this as a tightening-type episode rather than a credit or
recession event. Under a 3-vote mean, tactical exposure would be 1/3 (FCI off, trend
off, credit on). This is for context only, because the vote is not adopted.

## Optional spec: display-only credit panel
- Add `BAA10Y` to `MAPPING` (month-end, release lag 0).
- The dashboard card "Credit (watch, not in model)" shows the latest spread, its 12m
  MA, the vote state (spread ≤ 12m MA) and a chart of the spread with the MA and NBER
  shading.
- No change to strategies or metrics. Test: the vote is NaN until 12 months of data
  exist and uses only data up to the month.

## Sources
- FRED: BAA10Y, BAA, GS10, BAMLH0A0HYM2 (history restricted), NASDAQCOM, NASDAQ100,
  TB3MS. Downloaded 2026-12-16.
- Gilchrist, S. and Zakrajšek, E. (2012), "Credit Spreads and Business Cycle
  Fluctuations", *American Economic Review* 102(4). Background for the excess bond
  premium follow-up. Not tested here.
