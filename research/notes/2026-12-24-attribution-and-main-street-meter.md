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
