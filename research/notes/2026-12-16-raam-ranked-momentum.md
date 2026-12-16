# Validation: Giordano (2018) "Ranked Asset Allocation Model" (RAAM)

- Date: 2026-12-16
- Author: investment-researcher
- Source: G. Giordano, *Ranked Asset Allocation Model*, 2018 Charles H. Dow Award
  paper (CMT Association). Owner-supplied PDF.
- Verdict: **reject as a strategy for the account.** The claims cannot be replicated,
  and it decayed badly after publication. **Keep one idea:** its
  absolute-momentum-to-cash rule is a candidate *risk-off destination* for the QQQ
  framework (backlog #16).

Code: `research/scripts/2026-12-16-raam/raam.py`. Data: Yahoo Finance daily adjusted
OHLC for the 12 ETFs plus SPY, QQQ and AGG (downloaded 2026-12-16), and T-bills from
FRED.

## What the paper claims
A monthly rotation across the 11 risky ETFs of the 7Twelve portfolio (US large, mid
and small caps; EAFE; EM; REITs; commodities; materials; aggregate bonds; TIPS;
international Treasuries), with SHY as cash:

1. **Rank each ETF on four factors:**
   - 4-month momentum (M);
   - a GARCH/RiskMetrics volatility model (V);
   - 4-month average correlation with the others (C);
   - plus an ATR breakout "trend" adjustment (T).
2. Total rank = wM·Rank(M) + wV·Rank(V) + wC·Rank(C) − T (+ a tie-break).
3. Hold the **5 best ranked at 20% each**. Any of the 5 with negative momentum is
   replaced by cash.

Claimed for Jul 2004 to Nov 2017, **gross of all costs**: about 16% a year, Sharpe
1.94, worst year −0.6%, 2008 +3.0%, 2009 +54.5%, worst 3-month drawdown −6.1%.

## Problems in the paper itself
1. **Undisclosed weights.** wM, wV, wC and x are never given, and the volatility model
   is "proprietary".
2. **The ranking direction contradicts itself.** Momentum is ranked so "greater
   momentum = greater rank", yet the 5 *lowest* totals are selected.
3. **The ATR rule as written is inert.** Lower band = highest low of 105 days + ATR,
   which sits above the low on essentially every day. Every asset is then always in the
   "−2" state, and T changes nothing. My replication confirms this: "T as written"
   gives identical results to "no T".
4. **Synthetic history.** DBC launched in Feb 2006 and IGOV in Jan 2009. The paper
   starts in Jul 2004 using "interpolated" series, so the 2008 result (its best
   selling point) partly depends on made-up prices.
5. **No costs, no out-of-sample period, no parameter sensitivity.** The 4-month
   lookback, 5 holdings, ATR lengths of 42/63/105 and the weights were all chosen on
   the full sample.
6. **"Max drawdown 3m"** is reported instead of the full peak-to-trough drawdown,
   which flatters the number.

## Replication
I followed the method it is built on, Flexible Asset Allocation (Keller & van Putten,
2012):
- weights wM = 1, wV = 0.5, wC = 0.5;
- rank 1 = best (highest momentum, lowest volatility, lowest correlation);
- RiskMetrics EWMA volatility (λ = 0.94), 10-day smoothed;
- the ATR band with the conventional sign (below the price), plus the version as
  written;
- **only ETFs that actually existed**, with no interpolation;
- signals at month end, held the following month, drifting weights;
- **0.10% on every buy and sell.**

| Strategy | Paper sample Jul-04 to Nov-17: CAGR / Sharpe / max DD | **After publication Dec-17 to Nov-26**: CAGR / Sharpe / max DD | 2008 | 2022 |
|---|---|---|---|---|
| Paper's claim (gross) | ~16% / **1.94** / n.a. | – | +3.0% | – |
| **RAAM replication (net)** | 9.5% / 1.01 / -13% | **4.2% / 0.22 / -12%** | +1.7% | -6.6% |
| RAAM replication, no costs | 10.4% / 1.10 / -12% | – | +2.3% | – |
| FAA (no T) | 9.2% / 0.98 / -13% | 5.0% / 0.31 / -12% | +1.7% | -6.8% |
| Momentum-only top 5 + cash filter | 10.7% / 0.91 / -17% | 5.1% / 0.26 / -17% | -4.0% | -7.7% |
| 7Twelve static, equal weight | 6.8% / 0.54 / -39% | 6.3% / 0.36 / -19% | -25.9% | -12.8% |
| 60/40 SPY/AGG | 7.2% / 0.74 / -32% | 9.0% / 0.61 / -20% | -21.1% | -15.8% |
| SPY | 8.9% / 0.61 / -51% | 13.7% / 0.71 / -24% | -36.8% | -18.2% |
| **QQQ** | 12.8% / 0.73 / -50% | **18.2% / 0.80 / -33%** | -41.7% | -32.6% |

Parameter neighbourhood after publication (Sharpe):
- weights wV, wC ∈ {0, 0.5, 1}: **−0.00 to 0.24**;
- top 3 / 4 / 6 holdings: −0.21 / 0.01 / 0.21.

**No variant worked after publication.**

### Reading
- **The paper's numbers cannot be reproduced.** A faithful, cost-free replication on
  real ETF history gets about half the claimed Sharpe (1.10 vs 1.94) and about 10% a
  year vs 16%. The gap is consistent with the hidden weights being fitted to that
  sample, plus synthetic early data.
- **In-sample it was genuinely good at limiting losses:** −13% max DD and positive in
  2008. That part is real. It is what absolute momentum plus a cash filter does in a
  long bear market.
- **After publication it decayed:**
  - Sharpe fell from about 1.0 to about 0.2–0.3, and return to 4–5% a year;
  - it trailed the static 7Twelve, 60/40, SPY and QQQ, and beat T-bills by only about 1–2% a year;
  - it was flat or negative in 2018, 2022, 2023 and 2024.

  The causes fit what is known about this style:
  - V-shaped recoveries (2020) punish a 4-month lookback;
  - stocks and bonds fell together in 2022, so "rotate to bonds" did not help;
  - a 2023–24 market led by US mega-caps rewarded *concentration*, which this design
    avoids by construction.
- It is a **low-volatility, multi-asset absolute-return product**, not a QQQ
  enhancement. Over 2017–26 it returned 4% a year against QQQ's 18%.

## Feasibility for a personal account
| Item | Assessment |
|---|---|
| Effort | Monthly. Download daily data for 12 ETFs, compute ranks, rebalance. Automatable in this repo (Yahoo data now reachable). About 15 minutes a month including orders. |
| Trades | About 3 positions change a month; one-way turnover about 32% a month. Fine at any broker with low commissions. With about USD 30–35k, each 20% slice is about USD 6–7k, so whole shares work. |
| Costs | About 0.8% a year at 0.10% per trade side. Wider spreads on IGOV, DBC and RWR would add more. |
| Tax | **This is likely the binding constraint.** For a non-US investor: US-domiciled ETFs carry 30% withholding on dividends (bond ETF interest is partly exempt) and potential US estate-tax exposure above USD 60k of US assets. Irish-domiciled UCITS equivalents exist for most sleeves, but not one for one. For a US taxpayer: monthly rotation creates mostly short-term gains taxed as income. Check your own situation. |
| Behaviour | Very high tracking error against QQQ. In 2023–24 it was flat while QQQ gained about 95%. Most people abandon such systems exactly before they would pay off. |
| Fit with the goal | Low. The goal is to hold QQQ long term and *scale* it. RAAM *replaces* QQQ with an 11-asset rotation. |

## What is worth keeping
- **Absolute momentum with a cash fallback** is the robust core of the method. It
  explains the 2008 result. It overlaps with our 10MMA trend vote, which is already the
  anchor.
- **Where risk-off money goes.** RAAM switches into bonds or other assets with positive
  momentum instead of cash. That deserves a fair test in the QQQ framework: when the
  suite cuts QQQ, should the freed money go to T-bills, intermediate Treasuries, or
  whichever of {Treasuries, gold, T-bills} has positive momentum? 2022 is the hard
  test, since bonds fell with stocks. This is backlog #16.
- Volatility and correlation ranking added little here.

## Caveats
- The replication is not identical to the paper: weights and the volatility model are
  undisclosed. The parameter grid covers the plausible choices.
- ETF adjusted prices from Yahoo are total-return approximations. ATR uses adjusted
  OHLC.
- The post-publication window is 9 years and contains about 2 bear markets.

## Sources
- Giordano, G. (2018), "Ranked Asset Allocation Model", Charles H. Dow Award, CMT
  Association.
- Keller, W. J. and van Putten, H. S. (2012), "Generalized Momentum and Flexible Asset
  Allocation (FAA): An Heuristic Approach", SSRN.
- Israelsen, C. (2010), *7Twelve: A Diversified Investment Portfolio with a Plan*,
  Wiley.
- McLean, R. D. and Pontiff, J. (2016), "Does Academic Research Destroy Stock Return
  Predictability?", *Journal of Finance* 71(1). Documents post-publication decay of
  published anomalies.
- Yahoo Finance daily data for VV, IJH, IJR, EFA, EEM, RWR, DBC, VAW, AGG, TIP, IGOV,
  SHY, SPY and QQQ, downloaded 2026-12-16. FRED TB3MS.
