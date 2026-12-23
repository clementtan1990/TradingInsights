# Graduated trend + FCI rules, with an FCI look-back

- Date: 2026-12-23
- Verdict: **reject** (both graduated rules); keep the live rule; the look-back is noted for the crash-odds evidence only
- Script: `research/scripts/2026-12-23-graduated-rules/run.py`
- Owner request: test (A) 50% off when trend is off, the other 50% off when the FCI signal is also off;
  (B) 100% unless both are off. Because the FCI is meant to lead, the FCI signal is also tested with a
  look-back: off if the 3-month FCI was 6 or more at any point in the last L months (L = 1, 6, 12, 18).

## Does the FCI at 6+ precede higher volatility? (COMP, 1972-2026)

| FCI signal | Look-back | Share of months | Realised vol, next 3 / 12 months | P(20%+ fall within 12 months) |
|---|---|---|---|---|
| off | current | 27% | 17.0% / 16.6% | 42% |
| on | current | 73% | 16.9% / 17.1% | 31% |
| off | 12m | 48% | 16.4% / 16.7% | 42% |
| on | 12m | 52% | 17.4% / 17.3% | 27% |
| off | 18m | 59% | 16.9% / 17.3% | 42% |
| on | 18m | 41% | 17.1% / 16.6% | 24% |

Average volatility afterwards is the same either way. The odds of a 20%+ fall are higher after the FCI
reaches 6, and a longer look-back makes the "on" state safer (24-27% vs 31%) at the cost of being
"off" half the time or more. So the leading information is about crash odds, not average volatility.

## Rules (Sharpe / worst drawdown / average exposure)

| Rule | COMP 1972-86 (unseen) | NDX 1987-2004 | NDX 2005-26 |
|---|---|---|---|
| Buy and hold | 0.07 / -58% / 100% | 0.46 / -81% / 100% | 0.70 / -50% / 100% |
| Trend only | 0.33 / -23% / 64% | 0.58 / -29% / 70% | 0.61 / -25% / 78% |
| **Live: FCI AND trend** | **0.49 / -15% / 47%** | 0.56 / -24% / 51% | 0.72 / -25% / 64% |
| Suite v1 | 0.31 / -22% / 69% | 0.60 / -27% / 67% | 0.79 / -33% / 75% |
| A, current FCI | 0.22 / -23% / 73% | 0.56 / -55% / 82% | 0.75 / -38% / 85% |
| A, 12m look-back | 0.19 / -23% / 71% | 0.62 / -40% / 78% | 0.72 / -38% / 84% |
| B, current FCI | 0.12 / -27% / 83% | 0.48 / -76% / 94% | 0.79 / -50% / 92% |
| B, 12m look-back | 0.06 / -27% / 78% | 0.62 / -54% / 85% | 0.75 / -50% / 91% |

(6m and 18m look-backs sit in between; see `rules_by_period.csv`.)

- Both rules raise return after 2005 (rule B: 14.7% a year vs 13.7% buy-and-hold) but give back most of
  the drawdown protection: -38% to -76% worst drawdowns against -24% / -25% for the live rule.
- Both fail the unseen 1972-86 period badly (Sharpe 0.06-0.24 vs trend 0.33 and live 0.49) and do not
  beat trend in 1987-2004 with any confidence (bootstrap 0.30-0.66).
- The best look-back differs by period (12m in 1987-2004, current in 2005-26): no plateau.

## Why

When the FCI has to confirm a cut, its blind spots become the rule's blind spots. In 2000-02 and 2008
trend turned off while the FCI was on (2008) or had already eased (2001-02), so rule A held 50% and rule B
held 100% through the worst falls. The "both off" state is the only one with negative average returns,
but the worst crashes did not happen in it. The earlier suggestion (in chat) that "0% only when both are
off" would keep most of the protection was wrong.

The symmetric version (exposure = average of the two votes, any one off cuts 50%) was tested earlier:
0.29 / -18%, 0.57 / -46%, 0.82 / -38%. It has the same weakness in 1987-2004.

## Conclusion

Keep the live rule (trend AND FCI) as the binary rule. If partial exposure is wanted, the averaging suites
(v1, or the proposed v2 with the real rate and NFCI) are the better route: they cut on several signals
and scale with volatility, so no single vote's blind spot decides the outcome.
