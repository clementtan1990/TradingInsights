# Indicator research protocol

The goal is a **suite of reliable, systematic indicators** that informs monthly
decisions in one personal account. It is not built for day trading. Every candidate
goes through the same tests, so results are comparable and cannot be cherry-picked.

## The framework the indicators feed

- **Cadence:** monthly. Signals are computed from month-end data, and positions are
  reviewed once a month (the dashboard rebuilds on the 3rd US trading day of the month).
- **Votes:** each indicator is a *vote* in [0, 1]. 1 means risk-on, 0 means risk-off,
  and values in between mean partial exposure (for example volatility targeting). A
  vote uses only data public at month end, with release lags applied.
- **Families:** a vote belongs to one family: price/trend, policy (FCI),
  credit, labour/recession, volatility or valuation. The suite should hold **at most
  one or two votes per family**, so each family covers a different failure mode.
- **Risk-off money:** held in the brokerage's high-interest cash account (owner
  preference). Backtests model it as 3-month T-bills (TB3MS). If the account's rate
  sits clearly below T-bills, reduce the modelled cash return to match.
- **Exposure:** `exposure = floor + (1 − floor) × mean(votes)`. The default weights are
  equal, and the floor (for example 50% for a long-term core) is the owner's choice.
  The live rule is suite v2 (adopted 2026-12-24): three equal families (price; policy; markets),
  times the vol scaler, in thirds. The earlier live rule was the special case "FCI AND trend".

## Standard tests (`research/lib/harness.py`)

Each candidate is run on:
- **Nasdaq Composite, 1972–86:** *unseen*. The FCI and the existing rules were not
  built on it.
- **Nasdaq-100, 1987–2004** and **2005–2026**: in-sample sub-periods.

Costs are 0.10% per unit of turnover. Cash earns 3-month T-bills. Positions change
the month after the signal.

Reported for each candidate:
1. **Prediction:** AUC of (1 − vote) for a drawdown of 20% or more in the next 12
   months, on the Nasdaq-100 and the Nasdaq Composite.
2. **Episode coverage:** share of 20%+ drawdowns since 1972 where the vote was off at
   the peak or within 3 months after it.
3. **Standalone and with trend:** buy-and-hold, trend, the candidate,
   mean(trend, candidate) and trend AND candidate, for each period.
4. **Composite:** mean(FCI, trend, candidate) vs mean(FCI, trend) on the Nasdaq-100
   1987–2026, plus a block bootstrap.
5. **Neighbourhood:** the parameter grid (3 round values). Change in Sharpe of
   mean(trend, candidate) vs trend in each period.
6. **Bootstrap:** 24-month blocks on Nasdaq Composite 1972–2026, mean(trend,
   candidate) vs trend.

## Pass criteria (6 checks)

| Check | Rule |
|---|---|
| Predictive | AUC ≥ 0.55 on both indices |
| Out of sample | mean(trend, candidate) beats trend on the unseen 1972–86 period |
| Stable | it beats trend in both Nasdaq-100 sub-periods |
| Plateau | at least 2 of the 3 grid values improve on trend (pooled across periods) |
| Significant | bootstrap P(better than trend) ≥ 0.8 |
| Additive | it improves the mean(FCI, trend) composite |

Verdicts:
- **adopt:** at least 5 of 6 checks pass, including *out of sample* and *plateau*,
  and there is a published mechanism.
- **candidate:** 3–4 checks pass. Keep it on the dashboard as display-only and
  retest it when better data arrives.
- **reject:** 2 or fewer checks pass.

Before a vote goes live it also needs an **implementation spec** (see
`TEMPLATE.md`) and the owner's approval.

## Discipline

- Use round parameters from the literature or convention. Never optimise to
  decimals.
- At most 3 grid values per parameter and at most 2 parameters per vote.
- Record every candidate tested in `research/scorecard.md`, failures included. A
  suite is only trustworthy if its rejections are visible.
- Re-run the whole scorecard yearly, and whenever the data pipeline changes.
