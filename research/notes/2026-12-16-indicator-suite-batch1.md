# Building a reliable indicator suite: batch 1 of literature classics

- Date: 2026-12-16
- Author: investment-researcher
- Backlog: new programme (#14). Feeds #3, #6, #11.
- Verdict:
  - **Trend (10MMA) stays the anchor.**
  - **No new vote is adopted.** Volatility targeting and the yield curve become
    **candidates**, shown on the dashboard and **shadow-tracked**.
  - Propose **suite v1 (shadow)**: mean(FCI, trend, curve) × volatility scaler, for
    owner review.
  - The live rule is unchanged.

Protocol: `research/PROTOCOL.md`. Harness: `research/lib/harness.py`. Scorecard:
`research/scorecard.md`. Code and outputs:
`research/scripts/2026-12-16-indicator-batch1/` (`run.py`, `suites.py`,
`scorecard.csv`, `details.txt`, `suites.csv`).

## Question
Which well-documented, systematic indicators can be relied on to scale QQQ exposure
monthly, and how much do they add over the trend filter already in use?

## Candidates and mechanisms
| Family | Candidate | Mechanism | Source |
|---|---|---|---|
| Price | 12m time-series momentum | Investors under- then over-react, so trends persist | Moskowitz, Ooi & Pedersen (2012) |
| Volatility | Scale exposure by 20% / realised vol | Volatility clusters but expected returns do not rise as much, so high vol lowers return per unit of risk | Moreira & Muir (2017) |
| Labour | Unemployment above its 12m avg; claims above their 12m avg; Sahm rule | Bear markets cluster around recessions, which start when unemployment turns up | Sahm (2019); LEI |
| Rates | 10y−3m curve inverted | Inversion signals tight policy and comes before recessions | Estrella & Mishkin (1998) |
| Credit | Baa−10y above its 12m avg | Credit stress leads activity | Gilchrist & Zakrajšek (2012) |
| Policy | Paulsen FCI < 6 | Count of tightening pressures | Paulsen |

All use round, conventional parameters with a 3-value grid each. No optimisation.

## Results

### 1. Scorecard
See `research/scorecard.md`. **None** passed the adopt bar of 5 of 6 checks.

### 2. The one robust building block is price trend
Across all three periods (Sharpe, max DD):

| | COMP 1972–86 (unseen) | NDX 1987–2004 | NDX 2005–26 |
|---|---|---|---|
| Buy & hold | 0.07, -58% | 0.46, -81% | **0.70**, -50% |
| Trend (10MMA) | **0.33**, -23% | **0.58**, -29% | 0.61, **-25%** |

Trend more than halves the drawdown in every era. After 2005 it **costs return**
(Sharpe 0.61 vs 0.70): strong bull markets with sharp V-shaped dips punish a monthly
trend filter. Its 8-month variant also fails (see `2026-12-16-fci-robustness.md`).
So even the anchor is robust in *drawdown control*, not in return.

### 3. Macro votes depend on the era
Labour, credit, Sahm and the FCI all **help after 2005** (ΔSharpe +0.02 to +0.22)
and **hurt in 1972–86** (−0.14 to −0.29). In the inflationary 1970s–80s:
- unemployment and spreads rose with inflation and rates, not ahead of equity bears;
- the Sahm rule fired after recessions had begun (it warned before only 14% of
  peaks);
- the post-2005 sample is dominated by 2008 and 2022, which these signals happen to
  suit.

A suite built only on macro votes would likely have been tuned to the last 20 years.
That is the main risk this programme has to manage.

### 4. Two candidates behave better than the rest
- **Volatility targeting** has the best drawdown prediction (AUC 0.63 NDX, 0.58
  COMP). Standalone it beats buy-and-hold in both NDX periods (Sharpe 0.58 vs 0.46,
  0.78 vs 0.70) and was inactive in 1972–86. It works on a different axis from trend:
  it *de-risks fast* in turbulent months and *stays invested* in calm uptrends. It
  needs nothing from macro data and has no release lag.
- **The yield curve (10y−3m > 0)** is the only vote that helped in **all three**
  periods, including the unseen one: ΔSharpe +0.02, +0.04, +0.04. Trend AND curve on
  1972–86 had Sharpe 0.58 vs 0.33. The gains are small and the bootstrap is
  inconclusive (P = 0.68). Known cost: long inversions such as 2022–24 keep a vote off
  through bull markets.

### 5. Suites compared (Sharpe / max DD / average exposure)
| Suite | COMP 1972–86 (unseen) | NDX 1987–2004 | NDX 2005–26 |
|---|---|---|---|
| Buy & hold | 0.07 / -58% / 100% | 0.46 / -81% / 100% | 0.70 / -50% / 100% |
| Trend | 0.33 / -23% / 64% | 0.58 / -29% / 70% | 0.61 / -25% / 78% |
| **Live: FCI AND trend** | – | 0.56 / -24% / 51% | 0.71 / -25% / 64% |
| mean(FCI, trend) | – | 0.57 / -46% / 73% | **0.82** / -38% / 78% |
| mean(trend, curve) × volscale | **0.35** / -18% / 70% | 0.61 / -29% / 69% | 0.67 / -31% / 76% |
| **mean(FCI, trend, curve) × volscale** | (FCI n/a) | **0.61** / -25% / 66% | 0.79 / -33% / 74% |
| 50% core + 50% × [mean(trend, curve) × volscale] | 0.19 / -38% / 85% | 0.54 / -60% / 85% | 0.71 / -41% / 88% |

- **No suite dominates in every era.** That is the honest answer to "reliable": the
  achievable goal is *consistently acceptable*, not *always best*.
- `mean(FCI, trend, curve) × volscale` is the most balanced. It is at or above trend
  on Sharpe in every period where it can be tested, uses 4 families, has max DD of
  -25 to -33%, and averages 66–74% invested (the live rule: 51–64%). It is a
  reasonable **v1 suite to shadow-track**.
- Expected improvement over trend alone is modest (+0.03 to +0.18 Sharpe) and partly
  in-sample, because of the FCI. Expect it to *cut drawdowns roughly in half against
  buy-and-hold* and *trail buy-and-hold in strong bull markets*. That is the trade
  this framework makes.

## Caveats
- Only about 12 large drawdowns since 1972. Every difference has wide error bands.
- 1972–86 uses the Nasdaq Composite, and before 1982 the FCI can't be computed.
- The volatility scaler turns over a lot (120–160 changes over the period). Costs are
  included, but in practice round exposure to 10% steps.
- Monthly signals cannot react to 1987- or 2020-style crashes inside a month.

## Verdict and next step
1. **Keep the live rule.** Adoption of any new vote needs at least 5 of 6 checks, and
   nothing qualifies yet.
2. **Shadow-track forward** (implementation spec below). Compute suite v1, its
   components and the live rule every month from now on, and record them. This builds
   *genuinely out-of-sample* evidence, the only kind that cannot be over-fitted. Review
   after 12 months, or after any 15% drawdown.
3. **Batch 2 candidates** (proposed, in priority order):
   - Where to go when risk-off: Treasuries vs T-bills (dual momentum, Antonacci).
   - Volatility-targeting windows (1m vs 3m) and rounding.
   - Excess bond premium (#12, needs `federalreserve.gov`).
   - Valuation such as CAPE or earnings yield vs T-bills, for long-horizon sizing of
     the core floor (needs a Shiller data source).
   - Dollar trend; Fed funds direction.
   - Breadth, if a free constituent source is found.

**Current readings (November 2026):**
- Trend: off.
- FCI: off.
- Curve: on (10y−3m = +0.85).
- Volatility scaler: 0.42 (realised vol about 48%: daily moves of -6.4%, -5.6% and
  +6.9% in November).

| Rule | Exposure |
|---|---|
| Live rule | 0% |
| Suite v1 | (0 + 0 + 1) / 3 × 0.42 ≈ **14%** |
| With a 50% core | 57% |

Every framework tested says *reduce*. They differ only in how much.

## Implementation spec: votes framework plus shadow suites (extends #11)
- Build #11 (`insights/votes.py`, composite exposure, diagnostics) as already
  specified.
- Votes to register:
  - `trend_10mma`;
  - `fci_below_6`;
  - `curve_10y3m_positive` (GS10 − TB3MS > 0, lag 0);
  - `volscale_20` (min(1, 0.20 / within-month realised vol of daily NDX log returns)).
    This is a multiplier, not a vote.
- Suites:
  - `live` = fci × trend (the decision rule; unchanged);
  - `suite_v1_shadow` = mean(fci, trend, curve) × volscale, rounded to 10%;
  - `trend_only` and `buy_hold` as references.
- **Shadow log:** append each month's readings and exposures to
  `docs/data/shadow_log.csv` (columns: month, each vote, each suite's exposure, NDX
  return of the following month once known). Never rewrite past rows. That makes it a
  true forward record.
- Dashboard: a "Suite monitor" card with a table of votes (on/off/scaler) and the
  exposure for each suite, plus the shadow-log performance since inception.
- Acceptance:
  - the live rule's metrics are unchanged;
  - the shadow log is append-only (a test checks that existing rows are preserved);
  - each vote is point-in-time (tested).

## Sources
- Faber, M. (2007), "A Quantitative Approach to Tactical Asset Allocation", *Journal
  of Wealth Management*.
- Moskowitz, T., Ooi, Y. H. and Pedersen, L. H. (2012), "Time Series Momentum",
  *Journal of Financial Economics* 104(2).
- Moreira, A. and Muir, T. (2017), "Volatility-Managed Portfolios", *Journal of
  Finance* 72(4).
- Estrella, A. and Mishkin, F. (1998), "Predicting U.S. Recessions: Financial
  Variables as Leading Indicators", *Review of Economics and Statistics* 80(1).
- Sahm, C. (2019), "Direct Stimulus Payments to Individuals", Hamilton Project
  (origin of the Sahm rule).
- Gilchrist, S. and Zakrajšek, E. (2012), *American Economic Review* 102(4).
- Antonacci, G. (2014), *Dual Momentum Investing*.
- FRED series downloaded 2026-12-16: NASDAQ100, NASDAQCOM, TB3MS, GS10, BAA, UNRATE,
  ICSA, SAHMREALTIME, plus the FCI inputs.
