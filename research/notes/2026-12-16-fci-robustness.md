# How good is the FCI at calling drawdowns and volatility, and how robust is FCI + 10MMA?

- Date: 2026-12-16
- Author: investment-researcher
- Backlog item: #2 (and it sets up #3–#5, #11)
- Verdict:
  - **FCI as a drawdown or volatility predictor: reject.** It has no general skill.
  - **FCI + 10MMA (AND) as the live rule: keep unchanged, no parameter changes.** It is
    modestly useful and statistically weak. Its value comes from one kind of bear market.
  - **Move to a graduated "votes" framework: adopt as the direction.** Switch the live
    rule only once at least two more independent votes (credit, recession) are
    researched. See the implementation spec.

Scripts: `research/scripts/2026-12-16-fci-robustness/`. Data: FRED, downloaded
2026-12-16, with the corrected pipeline (release lags, real wages, T-bill cash,
0.10% per switch). Monthly sample from Jan 1987 to Nov 2026 (479 months), plus daily
NDX for forward drawdowns and volatility.

## Question
1. Does a high FCI warn of large Nasdaq-100 drawdowns and high volatility?
2. Is the FCI + 10MMA rule robust, or does it depend on its exact parameters and a
   few episodes?
3. What structure lets new leading indicators be added without over-fitting?

## Mechanism (what the FCI is)
Paulsen's FCI counts how many of 8 policy and macro pressures have tightened over 12
months: rates, curve, fiscal, money, oil, inflation, real wages. It measures
**pressure building from policy and inflation**. It does not measure stress in
markets or the economy. When something breaks, the Fed cuts, yields fall, the curve
steepens and oil drops, so **the FCI reads "easy" during crises**. That one fact
explains most of what follows.

## Results

### 1. Drawdown prediction: no general skill
AUC for "the next h months contain a drawdown worse than X". 0.5 is a coin flip and
1.0 is perfect.

| Event | Base rate | FCI level | FCI ≥ 6 | NDX < 10MMA | Trailing 3m vol |
|---|---|---|---|---|---|
| 6m DD ≤ -15% | 31% | **0.47** | 0.54 | 0.59 | 0.63 |
| 12m DD ≤ -20% | 31% | **0.45** | 0.51 | 0.55 | 0.61 |
| 12m DD ≤ -30% | 16% | **0.54** | 0.55 | 0.61 | 0.70 |

The result is the same in both sub-periods. FCI AUC was 0.44 for 1987–2004 and 0.46
for 2005–2026. The *easiest* FCI bucket (≈2) has the **highest** chance of a 20%
drawdown in the next 12 months (44%, against 18–33% elsewhere), because easy readings
cluster in and just after crises.

### 2. Volatility prediction: nothing beyond trailing volatility
Regressing log forward realised vol on log trailing 3-month vol gives R² 0.42 at a
3-month horizon. Adding the FCI leaves R² at 0.42, with a coefficient of about 0.
The rank correlation of the FCI with next-12m vol is -0.26 (high FCI goes with
*lower* forward vol). Volatility clusters, and trailing volatility is the predictor.
Use vol targeting for vol (backlog #6), not the FCI.

### 3. What the FCI does catch: tightening-driven bear markets
NDX drawdowns of more than 20% from the 1-year high, using monthly positions. "Off"
is the first month the filter went to 0, counting from 6 months before the peak.

| Peak → trough | Depth | FCI at peak | FCI off | Trend off | B&H | Trend only | FCI only | FCI + trend |
|---|---|---|---|---|---|---|---|---|
| Oct-87 → Oct-87 (crash) | -40% | **7.3** | Jun-87 | Oct-87 | -27% | -27% | 0% | 0% |
| Jul-90 → Oct-90 (recession) | -33% | 2.3 | – | Jan-90 | -23% | -12% | -23% | -12% |
| Jul-98 → Oct-98 (LTCM) | -23% | 2.0 | – | Aug-98 | +2% | -14% | +2% | -14% |
| Mar-00 → Oct-02 (dot-com) | -83% | **7.0** | Nov-99 | May-00 | -77% | -24% | -59% | +10% |
| Oct-07 → Nov-08 (GFC) | -54% | 1.7 | – | Jan-08 | -47% | -25% | -47% | -25% |
| Aug-18 → Dec-18 (Fed hikes) | -23% | **6.0** | Jul-18 | Oct-18 | -17% | -9% | +1% | +1% |
| Feb-20 → Mar-20 (Covid) | -28% | 1.7 | – | Mar-20 | -8% | -8% | -8% | -8% |
| Nov-21 → Dec-22 (inflation) | -36% | **6.0** | Jul-21 | Jan-22 | -32% | -6% | +2% | +2% |
| Feb-25 → Apr-25 (tariffs) | -23% | 1.3 | – | Mar-25 | -6% | -7% | -6% | -7% |

- **4 of 9 episodes were tightening-driven** (1987, 2000, 2018, 2022). The FCI was at 6
  or above **1–5 months before the peak**, and FCI + trend avoided almost the whole
  loss. Here the FCI adds value over trend alone (1987: 0% vs -27%; 2000–02: +10% vs
  -24%).
- **5 of 9 were shock, credit or recession driven** (1990, 1998, 2008, 2020, 2025). The
  FCI read easy (1.3–2.3) and gave no protection. The trend filter did all the work,
  late and partially.
- The current episode (Jul–Nov 2026: FCI at 6, NDX -11% while trend was still on) is
  tightening-type. The FCI veto has already helped here.

### 4. The cost of the FCI veto
Months where the trend was on but FCI ≥ 6 kept the rule in cash: 80 months, 18
episodes.
- NDX returned 11.4%/yr in those months at 25% vol, against 4.4% for T-bills. In other
  trend-on months it returned 18.1%/yr at 18% vol. Vetoed months are worse and riskier,
  but on average still beat cash.
- Big saves: 1987 (-21%), 2026 (-11%), 2000 H2 (-5%), 2018 (-4%). Big misses: 1994–95
  (+44%), 1989 (+20%), 1997 (+20%), 1999–2000 (+12%), 2023 (+9%).
- **Random-veto test:** the FCI's veto timing beats 94% of random vetoes of the same
  number of trend-on months (Sharpe 0.63 vs a median of 0.50). That is real but modest
  skill.
- **Block bootstrap (24-month blocks), AND vs trend-only:** the Sharpe difference has a
  90% CI of [-0.15, +0.14] and P(better) = 48%. **The improvement over trend alone is
  not statistically distinguishable from zero.** That is expected with about 4 decisive
  episodes in 40 years.

### 5. Parameter robustness
Sharpe in excess of T-bills, 1987–2026, FCI 3m average:

| MA \ threshold | 5 | 6 | 7 | Trend only |
|---|---|---|---|---|
| 6 | 0.51 | 0.62 | 0.66 | 0.57 |
| 8 | 0.40 | 0.50 | 0.54 | 0.45 |
| 10 | 0.53 | **0.63** | 0.67 | 0.58 |
| 12 | 0.51 | 0.62 | 0.66 | 0.56 |

- **Threshold:** 6–7 is a plateau and 5 is clearly worse, since it vetoes too often.
  Since the real-wage fix, 7 looks slightly better than 6. That is an in-sample
  observation and not a reason to change the threshold.
- **FCI smoothing (1/3/6 months):** results are similar. Keep 3.
- **Trend window: this is the fragile part.** MA 6/10/12 perform similarly, but **MA 8
  is much worse** (max DD -56% vs -29%). The whole gap comes from 2000–03 whipsaws:
  MA8 switched 12 times for -37%, while MA10 switched 4 times for +8%. The trend
  filter's record depends on the path through a handful of bear-market rallies.
  Averaging the 6/8/10/12 signals did not fix it (Sharpe 0.56, max DD -34%) and
  doubled turnover. Keep 10, but treat its -29% max drawdown as luckier than a
  typical outcome.
- Across all 36 threshold × MA × smoothing variants, AND beat trend-only on Sharpe in
  78%. The median cost was -0.6%/yr CAGR, and the median max drawdown was 11pp better.

### 6. Combination structure: AND vs graduated

| Rule (MA10, FCI < 6) | CAGR | Vol | Sharpe | Max DD | Avg exposure | Switches |
|---|---|---|---|---|---|---|
| Buy & hold | 14.1% | 23.5% | 0.55 | -81% | 100% | 0 |
| Trend only | 12.1% | 17.2% | 0.58 | -29% | 75% | 67 |
| **AND (live)** | 11.3% | 13.9% | 0.63 | **-25%** | 58% | 70 |
| Graduated: 50% × FCI vote + 50% × trend vote | **13.5%** | 16.3% | **0.68** | -46% | 76% | 88 |
| 50% core + 50% AND | 13.2% | 16.8% | 0.65 | -51% | 79% | 70 |

- **AND** is a 2-vote veto: either vote off sends the position to 0. It gives the best
  drawdown control, but you are out of the market 42% of the time and give up
  2.8%/yr against buy-and-hold.
- **Graduated** keeps most of the return and has the best Sharpe across all 36
  variants, beating trend-only in 100% of them. But its max drawdown is -46%, because
  in shock crashes (2008) the FCI vote stays "on" and holds half the position.
- That is the core trade-off. **With only these two votes, graduated exposure inherits
  the FCI's blind spot.** The fix is not to tune parameters. It is to add votes that
  *see* the crashes the FCI misses.

## Caveats
- Few independent events: 9 large drawdowns and 18 veto episodes. Every comparison here
  has wide error bands. Treat the numbers as indicative.
- Monthly signals cannot react inside a month (1987, Covid).
- Paulsen designed the FCI after most of this sample, so it is largely in-sample.
- The latest data vintages are used, not ALFRED vintages. The NDX is price-only.
- Forward-drawdown windows overlap, so AUCs are descriptive.

## Verdict and next step
1. **Keep the live rule (FCI < 6 AND NDX > 10MMA) unchanged.** No parameter change is
   justified. 6 vs 7 and the MA window are within noise.
2. **Reframe the FCI** on the dashboard and in decisions as a *"tightening-regime"*
   vote. It is not a crash or volatility warning. It is useful in policy-driven bear
   markets and blind to shocks.
3. **Next research priorities**, chosen to cover the FCI's blind spot rather than add
   more of the same:
   - #4 **credit spreads** (HY OAS): 1998, 2008, 2020 were credit and shock events.
   - #5 **recession and labour** (claims, Sahm rule): 1990, 2001, 2008.
   - #6 **volatility regime**: the only family with real skill on forward volatility
     here (trailing-vol AUC 0.61–0.70).
4. Once two of these are researched, compare **AND** with **graduated votes** using a
   core floor. Graduated is the better fit for a long-term holder if the new votes
   close the drawdown gap.

**Current read (November 2026 data):** both votes are off (FCI 6.0, NDX below its
10MMA). Under AND, graduated or ensemble rules alike, the tactical exposure is 0.
This is a tightening-type episode, the kind where the FCI has historically been right.
That supports reducing QQQ. A core floor (e.g. 50%) remains a reasonable choice for a
long-term holder while the evidence base is this thin.

## Implementation spec: indicator "votes" framework (adopt, but build only on approval)
Goal: make adding a leading indicator a small, testable change, and stop rewriting
the backtest each time.

- **`insights/votes.py`:** a registry of vote functions. Each takes the release-lagged
  monthly panel and returns a Series in {0, 1} (NaN while not yet available) plus
  metadata (name, family, description, source note).
  - Initial votes: `trend_10mma` (family: price) and `fci_below_6` (family: policy).
- **Composite exposure:** `exposure = floor + (1 − floor) × mean(available votes)`,
  with equal weights. Config: `CORE_FLOOR` (default 0.0) and `COMBINE` ∈ {`and`,
  `mean`}. The live default stays `and` with floor 0.0, so the current results
  reproduce exactly.
- **Backtest** fractional exposure using the existing `run_overlay`, which already
  supports it.
- **Evaluation report per vote** (written to `docs/data/vote_diagnostics.csv` and a
  dashboard table):
  - AUC for 12m DD ≤ -20%;
  - episode coverage (which of the 9 drawdown episodes it was off for before the
    trough);
  - correlation with the other votes;
  - time off;
  - marginal Sharpe and max-DD change when added to the composite, for the full period
    and after 2005.
- **Dashboard:** show the current state of each vote, the composite exposure %, and an
  "episode coverage" matrix (votes × episodes).
- **Acceptance:**
  - the `and` / floor 0.0 configuration reproduces the current metrics to 3 decimal
    places;
  - tests cover exposure math and each vote's point-in-time behaviour;
  - adding a dummy vote in a test requires no changes outside `votes.py` and config.

## Sources
- FRED series: DGS10, DGS2, MTSDS133FMS, M2REAL, WTISPLC, CPIAUCSL, AHETPI, USREC,
  NASDAQ100 (daily and month-end), TB3MS. Downloaded 2026-12-16.
- Baseline and fixes: `research/notes/2026-12-16-baseline-audit.md`.
