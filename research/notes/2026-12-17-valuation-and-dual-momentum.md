# Valuation votes (Paulsen's "Troubling Trio") and dual momentum

- Date: 2026-12-17
- Author: investment-researcher
- Backlog items: #18 (valuation), #24 (dual momentum)
- Verdict:
  - **Trio as a 4th QQQ vote: needs-more-data.** It's the best candidate so far, so shadow-track it as "suite v2".
  - **Valuation votes on their own: reject** as timing signals. Keep them as context for long-horizon expectations.
  - **Dual momentum for VWRA: reject** as a replacement for trend.

## Question
The owner wants one exposure built from several families of signals: momentum, leading
macro indicators and valuation ("quantamental"). Paulsen's 2026 piece argues that three
valuation gauges are all stretched at once:
1. the real S&P 500 price against its trendline;
2. real S&P 500 earnings against their trendline;
3. households' equity share of financial assets.

Do these gauges carry timing information, and does dual momentum fix the weak VWRA results?

## Data and point-in-time handling
- **Shiller S&P 500 monthly** (via the `datasets/s-and-p-500` GitHub mirror): real price,
  earnings, CPI, 1871 to 2026. Earnings are lagged 6 months for reporting.
- **Fed Z.1 `BOGZ1FL153064486Q`** (households' corporate equities as % of financial assets),
  quarterly from 1945. Each quarter counts as known 5 months after the quarter's first month,
  roughly when the Z.1 release comes out.
- **Fitting without hindsight.** Paulsen fits each trendline on the whole 1948–2026
  history, which uses future data. Here every trend, average and percentile is refitted each
  month using only data up to that month, from 1952 with 20 years minimum. Votes therefore
  start in 1972.
- **Prices:** ^GSPC daily (1928+), MSCI World (1972+), MSCI ACWI (1988+), SPY and EFA
  total-return ETFs (2001+). Cash is T-bills; costs are 0.10% per switch.

**Current readings (November 2026):** every gauge is stretched.

| Gauge | Reading |
|---|---|
| Household equity share | **48.9%**, the highest since 1952, against a 24-point lower real-time average |
| Real price vs log trend | **+81%**. Paulsen reports +38.6%, but I can't reproduce his trend; his stated slope of 4.33% a year compares with 3.3% here. The direction agrees. |
| Real EPS vs trend | **+68%** |
| CAPE | **39.6**, the 96th percentile since 1952 |

## Results: valuation
**What the gauges predict on the S&P 500 since 1972** (rank correlation with forward returns;
negative means expensive is followed by weak returns):

| Gauge | 12m | 36m | 60m | AUC, 20% fall within 12m |
|---|---|---|---|---|
| Real price vs trend | −0.04 | −0.05 | −0.17 | 0.61 |
| Real EPS vs trend | 0.01 | −0.09 | −0.28 | 0.55 |
| Household equity gap | −0.09 | −0.15 | **−0.28** | **0.66** |
| CAPE percentile | 0.00 | −0.02 | −0.18 | 0.56 |

Valuation tells you about the **next 3–5 years, not the next 12 months**. Household
allocation is the strongest gauge, which fits the published work on "average investor equity
allocation".

**As standalone votes, mixed 50/50 with trend** (Sharpe change against trend alone):
- **None passes the protocol.**
  - **1972–86:** valuations were never stretched, so each vote stayed on and only diluted
    trend (−0.14 for every gauge).
  - **2005–26:** the gauges have been stretched for most of the last decade, so they kept
    you out of a strong market.
  - **Bootstrap:** P(better) was 0.14–0.53.
- **Price vs trend** is the only gauge with a plateau (3/3). It helped 1987–2004 by +0.22 and
  the NDX by +0.18, but did nothing on ACWI.

**As a 4th vote in QQQ suite v1**, mean(FCI, trend, curve, valuation) × vol scaler (NDX,
Sharpe change against suite v1):

| 4th vote | 1988–2004 | 2005–26 | 1988–2026 | Max DD (suite v1) | Boot P |
|---|---|---|---|---|---|
| Trio (2 of 3), loose thresholds (20%/20%/10 pts) | +0.01 | −0.02 | −0.01 | −31% (−33%) | 0.29 |
| **Trio, default (30%/30%/15 pts)** | **+0.04** | **+0.03** | **+0.03** | **−31% (−33%)** | **0.85** |
| Trio, strict (40%/40%/20 pts) | +0.05 | +0.04 | +0.04 | −34% (−33%) | 0.99 |
| Household gap < 15 pts | +0.05 | +0.03 | +0.04 | −35% | 0.98 |
| Real price dev < 30% | +0.08 | 0.00 | +0.04 | −31% | 0.96 |

The default trio improves both sub-periods, two of three settings help, the bootstrap is at
0.85, and the worst drawdown is 2 points smaller. Return is unchanged at 12.6% a year. It's a
small but consistent gain, and it adds a third family of signals (valuation) to the suite.
It can't be checked on the unseen 1972–86 period, because the FCI isn't available that far
back. That's why it goes to shadow tracking rather than adoption.

## Results: dual momentum (Antonacci)
Each month, hold the stronger of US and non-US stocks over 12 months if it beat T-bills;
otherwise hold cash.

| Sharpe / worst drawdown | 1973–87 | 1988–2004 | 2005–26 | 1973–2026 | CAGR 1973–2026 |
|---|---|---|---|---|---|
| Buy & hold World | 0.04 / −43% | 0.19 / −48% | 0.38 / −55% | 0.23 / −55% | 6.9% |
| Trend on World (10m) | **0.26** / −19% | 0.19 / −26% | **0.54** / −15% | 0.34 / −26% | 7.7% |
| Dual momentum 12m (US vs World) | 0.22 / −21% | **0.64** / −16% | 0.44 / −28% | **0.44** / −28% | **9.0%** |
| Dual momentum 9m / 6m | 0.28 / 0.28 | 0.60 / 0.21 | 0.38 / 0.40 | 0.42 / 0.31 | |

| Classic GEM, total-return ETFs | 2002–12 | 2013–26 | 2002–26 |
|---|---|---|---|
| Buy & hold SPY | 0.38 / −51% | 0.90 / −24% | 0.67 / −51% |
| 50/50 SPY + EFA | 0.39 / −54% | 0.70 / −26% | 0.55 / −54% |
| Trend on 50/50 | **0.77** / −18% | **0.65** / −13% | **0.70** / −18% |
| GEM 12m (SPY vs EFA) | 0.71 / −24% | 0.54 / −20% | 0.61 / −24% |

- **The headline win comes from one era.** Dual momentum beats trend over 1973–2026 (Sharpe
  0.44 vs 0.34, bootstrap 0.85, +1.3% a year). Almost all of that comes from 1988–2004, when
  it held the US through Japan's collapse.
- **It loses to trend in 1973–87 and 2005–26.** In the clean total-return ETF test from 2002,
  it trails a simple trend filter in both halves.
- **It's sensitive to the lookback:** 6 months gives 0.31 overall.
- It would also mean switching between a US ETF and a global ETF, adding tax and FX
  friction. **Rejected as the VWRA rule.**

## Recommendation
1. **Shadow-track suite v2 on the QQQ page:** mean(FCI, trend, curve, trio) × vol scaler,
   rounded to 10%. Families: macro policy (FCI), momentum (trend), rates (curve), valuation
   (trio), and risk (vol). Today it reads 0% for the trio, which pulls exposure lower than
   suite v1.
2. **Display the valuation gauges** (the three Paulsen measures plus CAPE, as real-time
   percentiles) as a "Long-Horizon Valuation" panel on both pages. Present it as context for
   3–5 year expectations and for sizing the long-term core, not as a timing signal.
3. **VWRA:** keep the trend rule, or hold it unmanaged with trend as a warning light.
   Neither dual momentum nor valuation improved it on ACWI.
4. **Possible retest:** ex-US index history before 2001 (MSCI EAFE from 1970) would allow a
   true US vs ex-US test, but no free source was found.

## Caveats
- Valuation has stayed stretched for long periods (1995–2000, 2017–2026). Any rule that leans
  on it gives up a lot of return in strong bull markets.
- The household series is revised in later Z.1 releases; the latest vintage is used here
  (no ALFRED vintages).
- The Shiller mirror on GitHub is a third-party copy of Shiller's data and may lag his site.

Code: `research/scripts/2026-12-17-valuation-dualmom/` (`common.py`, `valuation.py`,
`dualmom.py`, `suite_sens.py` and their CSV outputs).
