# FCI look-back in the rules, what each suite v2 vote avoided, and the Main Street Meter

- Date: 2026-12-24
- Verdicts: FCI look-back **reject**; Main Street Meter as an overlay **reject**, as long-horizon context **useful**
- Scripts: `research/scripts/2026-12-24-attribution-msm/` (`attribution.py`, `msm.py`, shared `common.py`)

## 1. Does an FCI look-back help inside the live rule or the suites?

FCI vote off if the 3-month FCI was 6+ at any point in the last L months. Sharpe / worst drawdown:

| Rule | L | COMP 1972-86 | NDX 1987-2004 | NDX 2005-26 |
|---|---|---|---|---|
| Live rule | current | **0.49** / -15% | 0.56 / -24% | **0.73** / -25% |
| Live rule | 12m | 0.38 / -14% | **0.64 / -17%** | 0.49 / -25% |
| Suite v2 | current | **0.39** / -15% | 0.62 / -30% | **0.82** / -26% |
| Suite v2 | 12m | 0.36 / -15% | 0.65 / -29% | 0.78 / -26% |
| Suite v1 | current | **0.31** / -22% | 0.60 / -27% | **0.80** / -33% |
| Suite v1 | 12m | 0.25 / -22% | 0.64 / -22% | 0.72 / -33% |

A look-back helps 1987-2004 and hurts the other two periods in every rule. It mainly keeps the FCI off
for longer (live-rule exposure falls from 51-63% to 38-44%). The leading information is real (crash odds
after a 6+ reading are higher), but the months it keeps you out still have positive returns on average.

## 2. What the curve, real rate and NFCI votes did in suite v2

Leave-one-out: suite v2 minus suite v2 without the vote.

| Vote | dSharpe 72-86 / 87-04 / 05-26 | NDX 1987-2026: excess return gained in crashes / outside crashes |
|---|---|---|
| FCI | -0.07 / +0.03 / +0.04 | +10% / +4% |
| Curve | -0.05 / +0.07 / -0.04 | -4% / +22% |
| Real rate | +0.06 / +0.03 / -0.02 | +12% / -31% |
| NFCI | -0.04 / +0.05 / +0.02 | +6% / +10% |

By crash (percentage points of suite v2 return, peak month to trough month):

| Peak | Market | Suite v2 | FCI | Curve | Real rate | NFCI |
|---|---|---|---|---|---|---|
| 1973-01 | -49% | +5% | -4 | -8 | +6 | +3 |
| 1981-05 | -20% | +3% | -8 | -1 | +3 | +3 |
| 1983-06 | -28% | -14% | -3 | -4 | +6 | +1 |
| 1987-08 | -28% | -11% | +3 | -6 | +3 | +3 |
| 1989-10 | -22% | -13% | 0 | 0 | +6 | +2 |
| 2000-03 | -77% | -22% | +3 | +3 | +6 | -3 |
| 2007-10 | -45% | -24% | -3 | -3 | -2 | **+7** |
| 2018-08 | -17% | -10% | +3 | 0 | 0 | 0 |
| 2021-11 | -32% | -14% | +4 | -2 | -4 | -4 |

- **Real rate:** the biggest crash saver (1973, 1983, 1987, 1989, 2000) because real rates were above 2%
  going into most pre-2008 bear markets. It pays for this outside crashes (-31% over 1987-2026, mostly
  the 1990s bull market), and it was no help in 2022, when real rates were negative.
- **NFCI:** the 2008 vote (+7 points), also 1973, 1981 and 1987. Positive both in and outside crashes.
  It missed 2000 and 2022, when financial conditions looked calm.
- **Curve:** avoided almost nothing in crashes (it was "on" at 11 of 14 peaks). Its role is the
  opposite: it keeps exposure up in recoveries and long bull markets (+22% outside crashes). Its
  inversions led recessions by 1-2 years, too early for these crash windows.
- **FCI:** 1987, 2000, 2018 and 2022, the tightening bears; it cost in 1973 and 1981.

No single vote is good everywhere. The averaging works because their blind spots differ.

## 3. Main Street Meter (Paulsen)

MSM = consumer confidence / unemployment rate. Built from UMich sentiment (monthly from 1978) with the
OECD US confidence index filling earlier months (mapped to the UMich scale on the 1978-2024 overlap),
both and unemployment lagged one month.

Reproduction: peaks of 28.9 (1969), 28.7 (2000), 28.9 (2020); troughs 6.7 (1982), 6.6 (2009), 4.9
(2020); average since 1955 15.9 (his 16). November 2026: 11.7, 23rd percentile (his "about 12, 25th").

Forward S&P 500 total returns by quintile (1955-):

| MSM quintile | Full-sample: 1y / 3y a year | Paulsen's chart | Real-time quintiles: 1y / 3y |
|---|---|---|---|
| Q1 (low) | 17.1% / 14.2% | 17.0% / 14.3% | 15.0% / 12.3% |
| Q2 | 13.2% / 12.2% | 14.7% / 12.9% | 12.2% / 12.1% |
| Q3 | 8.1% / 12.0% | 9.3% / 11.6% | 7.4% / 12.4% |
| Q4 | 14.7% / 10.8% | 14.2% / 9.3% | 12.4% / 11.6% |
| Q5 (high) | 6.8% / 5.5% | 7.2% / 7.8% | 9.9% / 6.9% |

His table reproduces. With quintiles known at the time the pattern survives but is weaker, and it is
mainly a 3-year effect: high confidence relative to unemployment means low returns over the next 3 years.

As a monthly overlay (off in the real-time top quintile): 1 of 6 checks. AUC 0.64 / 0.58 is decent, but it
was never in its top quintile during 1972-86, it was off for long stretches of the 1990s and 2017-20
bull markets, and it cut Sharpe when added to suite v2 (0.39 → 0.29, 0.62 → 0.57, 0.83 → 0.81). The
trend version (confidence improving) also fails (1 of 6).

Conclusion: like valuation, the MSM sets long-run return expectations rather than timing. It belongs on a
long-horizon context panel (with the valuation trio, backlog #25), not in the suite. Today it is a
contrarian positive: low confidence relative to unemployment has historically preceded above-average
3-year returns.

## 4. One combined suite, 25% steps, and the MSM as a core-size dial (`combined_sizing.py`, `robustness.py`)

Owner request: combine suite v1 and v2 logic, try 25% steps, and test the MSM for position sizing.

**Combined suite.** Suite v2 already contains v1's votes (trend, FCI, curve) plus the real rate and NFCI.
Three ways of combining were tested: v2 (equal weights), the average of the v1 and v2 exposures, and
"families" (1/3 trend, 1/3 policy = FCI and real rate, 1/3 markets = curve and NFCI). Averaged over five
step sizes, Sharpe 1972-86 / 1987-2004 / 2005-26: v1 0.31 / 0.58 / 0.80, v2 0.36 / 0.60 / 0.83,
families 0.37 / 0.57 / 0.80. v2 and families are equivalent within noise; both beat v1 in 1972-86.

**Step size (Sharpe / worst drawdown):**

| Suite | 10% | 20% | 25% | 33% | 50% |
|---|---|---|---|---|---|
| v2, 1987-2004 | 0.62 / -29% | 0.59 / -30% | 0.54 / -36% | 0.64 / -20% | 0.61 / -31% |
| families, 1972-86 | 0.39 / -15% | 0.35 / -15% | 0.43 / -15% | 0.38 / -17% | 0.30 / -18% |

Rounding moves single cells by up to ±0.05 Sharpe with no consistent direction: an artefact of where the
steps fall, not a real effect. 25% steps cut position changes from about 5-7 to about 4 a year.
Do not pick a suite on its best-rounded cell.

**MSM as the core dial** (exposure = core + (1 - core) x suite, families suite, 25% steps). Core 50% when
the MSM is in its real-time bottom 40%, 25% in the middle, 0% in the top quintile; compared with a fixed
core of the same average size:

| Period | Avg core | No core | Fixed core | MSM core | P(MSM core better) |
|---|---|---|---|---|---|
| 1972-86 | 48% | 12.5%, 0.43, -15% | 9.7%, 0.17, -31% | 11.4%, 0.27, -31% | 0.99 |
| 1987-2004 | 24% | 12.9%, 0.61, -22% | 12.6%, 0.54, -44% | 14.0%, 0.62, -31% | 0.90 |
| 2005-26 | 31% | 11.7%, 0.80, -27% | 12.3%, 0.77, -34% | 12.3%, 0.77, -36% | 0.59 |

(CAGR, Sharpe, worst drawdown.) The MSM core averaged 9% in 1995-99 and 2015-19 (high confidence) and
about 50% in the 1970s and 2010-14. For an owner who wants a permanent core, sizing it with the MSM beats
a fixed core of the same size in two of three periods and ties in the third. Any core still lowers Sharpe
against no core: it buys staying invested, not risk-adjusted return. Today: MSM 23rd percentile → 50% core.

## 5. Suite v2 by family in thirds: correlations and the vol scaler (`families_vol.py`)

Owner decision: no position sizing yet; suite v2 = three equal families, rounded to thirds.

**Family correlations** (monthly family scores; policy and markets are averages of two votes):

| | Price | Policy | Markets |
|---|---|---|---|
| COMP 1973-2026: Price (trend) | 1 | 0.13 | 0.23 |
| Policy (FCI, real rate) | | 1 | 0.40 |
| NDX 1987-2026: Price (trend) | 1 | -0.01 | 0.11 |
| Policy (FCI, real rate) | | 1 | 0.24 |

Within families: FCI vs real rate 0.15, curve vs NFCI 0.17. The families are close to independent; policy
and markets lean the same way 87% of the time, trend agrees with each about 70% of the time.

**With vs without the vol scaler** (families, thirds; Sharpe / worst drawdown / average exposure):

| Period | With scaler | Without | P(scaler helps) |
|---|---|---|---|
| COMP 1972-86 | 0.38 / -18% / 65% | identical | n/a (Composite vol stayed below 20%) |
| NDX 1987-2004 | 0.58 / -25% / 61% | 0.53 / -58% / 78% | 0.69 |
| NDX 2005-26 | 0.81 / -27% / 81% | 0.71 / -41% / 89% | 0.95 |

The scaler changes the rounded exposure in 34% of months and is what caps the 2000-02 and 2008
drawdowns. Keep it. Current reading: 33% with the scaler, 67% without.

## Implementation (2026-12-24)

Suite v2 shadow tracking is implemented: `insights/votes.py` (real-rate and NFCI votes, `suite_v2`,
append-only `docs/data/shadow_log_v2.csv`, separate from the v1 log), FEDFUNDS / CPILFESL / NFCI in
`insights/config.py`, NFCI re-dated to its publication day (+5 days), Suite Monitor card, heatmap,
exposure history, drawdown and track-record charts. Backtest 1987-2026: CAGR 12.5%, Sharpe 0.69, worst
drawdown -27%, about 3.6 changes a year.

## 6. Trading frequency and costs of suite v2 (`trading_costs.py`)

NDX 1987-2026, account USD 31.6k (50 QQQ):

| Rule | Trades a year | Turnover a year | CAGR gross / at 0.25% per side | Sharpe | Worst DD | Syfe / FSMOne cost a year |
|---|---|---|---|---|---|---|
| Suite v2 without vol scaler | 2.2 | 0.80 | 13.3% / 13.1% | 0.61 | -58% | USD 8 / 13 |
| **Suite v2 (built: 1-month vol scaler)** | **3.6** | **1.36** | **12.7% / 12.3%** | **0.70** | **-27%** | **USD 13 / 22** |
| Suite v2, 3-month vol scaler | 2.7 | 1.00 | 11.8% / 11.5% | 0.65 | -26% | USD 9 / 17 |
| Live rule | 1.8 | 1.75 | 11.6% / 11.1% | 0.64 | -25% | USD 17 / 18 |

Turnover = sum of position changes (1.0 = one full switch in or out). The vol scaler adds about 1.4 trades
a year (1.6 of the 3.6 trades are vol-only, 2.1 come from votes). Because each step is a third, suite v2
turns over less of the account than the live rule's all-or-nothing switches. Costs are about 0.04% a
year on Syfe and 0.07% on FSMOne; even at 0.25% per side (several times real costs) CAGR falls by only
0.4 points. A slower (3-month) vol window trades less but gives up return and Sharpe: not worth it.

## 7. Execution timing (`execution_lag.py`)

The signal for month t uses only data published by the end of t (release lags: CPI, M2, oil, wages and
the deficit one month; NFCI five days after each Friday). The backtests trade at the close of t. The
workflow runs on the 20th of t+1, so in practice trades happen about three weeks later. Daily Nasdaq-100,
1987-2026, 0.10% costs:

| Rule | Trade at month end (backtest) | ~3rd business day | ~20th (current schedule) |
|---|---|---|---|
| Suite v2 | 12.7%, Sharpe 0.70 | 12.5%, 0.68 | 12.0%, 0.64 |
| Live rule | 11.4%, 0.63 | 11.8%, 0.65 | 11.4%, 0.61 |
| Trend only | 12.1%, 0.58 | 12.2%, 0.58 | 11.4%, 0.52 |

The three-week delay costs suite v2 about 0.7 points a year and 0.07 of Sharpe. Every input is already
public a few days after month end, so the workflow can run on the 5th (at least two US business days
after month end, after FRED posts the monthly averages).
