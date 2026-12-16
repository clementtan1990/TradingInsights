# Smart Money Index (SMI): feasibility and test as a vote

- Date: 2026-12-16
- Author: investment-researcher
- Backlog item: #22
- Verdict: **reject** as a vote (daily proxy, 2/6 checks); the true SMI is **not testable** with free data

## Question
Can the Smart Money Index be computed reliably and cheaply each month, and does it add
to the trend filter and to suite v1 out of sample? It would earn a place only if it warns
of drawdowns that the FCI, trend and yield curve miss, without hurting returns elsewhere.

## Mechanism
The classic SMI (Lynn Elgin, popularised by Don Hays) is:

    SMI_t = SMI_{t-1} - (Dow change over the first 30 min) + (Dow change over the last hour)

The story: emotional, news-driven orders fill at the open, and informed institutions
trade into the close. When the index makes new highs but the SMI does not, "smart money"
is said to be selling. The evidence for this is mostly practitioner chart work, not
peer-reviewed tests of timing.

The nearest academic work splits returns into **overnight** (previous close to open)
and **intraday** (open to close) legs. It finds that almost all of the US equity premium
since the 1990s was earned overnight (Cliff, Cooper & Gulen 2008), and that the two legs
belong to different clienteles (Lou, Polk & Skouras 2019). That work is about where
returns arrive, not about timing the market.

## Data: feasibility
| Need | Free source | Reach | Verdict |
|---|---|---|---|
| Dow at 10:00 and 15:00 ET each day (true SMI) | Yahoo 30m bars | **last 60 days only** | cannot backtest |
| same, 60m bars | Yahoo | last 730 days (from 2024-01) | cannot backtest |
| Long intraday history | paid (SentimenTrader SMI series, Bloomberg, Norgate, TickData) | decades | cost, and history can't be checked |
| Daily open and close (proxy) | Yahoo daily: ^IXIC from 1971, ^DJI from 1992, SPY from 1993, QQQ from 1999 | long | usable, with caveats |

**Index opens are unreliable data.** An index "open" is often worked out from stocks that
have not traded yet, which means yesterday's prices. On ^DJI before about 2000 the split
looks implausible: 1993–2004 shows overnight −1.4% a year and intraday +12.9%, the
opposite of the traded SPY. ^GSPC opens are copies of the previous close on most days
before 2010. ^IXIC opens look real back to 1971, but 1970s Nasdaq opens were dealer
quotes. Only ETF opens (SPY from 1993, QQQ from 1999) are actual trades.

A live, true SMI could be computed going forward from Yahoo 30m bars, provided the
pipeline captured them at least every 60 days. That would give a record with no tested
history, the same position as suite v1's shadow log but with no backtest behind it.

## Method
- **Proxy:** daily line = cumulative sum of [log(close/open) − log(open/previous close)],
  month-end value, no lag (prices are known at the close). Days whose open equals the
  previous close are dropped.
- **Votes:** the line is above its n-month moving average (grid 6/12/18, default 12), or
  its n-month change is positive (grid 3/6/12, default 6). The line trends structurally
  (overnight > intraday), so a level threshold would be meaningless.
- **Source:** ^IXIC (the only one covering the unseen 1972–86 period) for both the COMP
  and NDX tests. Robustness check: ^DJI, SPY and QQQ on NDX from 1993.
- **Testing:** standard harness (`research/lib/harness.py`), all 6 protocol checks. Then
  suite v1 with and without the SMI as a 4th vote. T-bill cash, 0.10% per unit of turnover.

## Results
**Protocol checks**

| Candidate | AUC NDX / COMP | Warned | Time off | ΔSharpe COMP 72–86 (unseen) | NDX 87–04 | NDX 05–26 | Plateau | Boot P | Checks |
|---|---|---|---|---|---|---|---|---|---|
| SMI proxy > 12m MA | **0.61 / 0.61** | 79% | **58%** | −0.21 | −0.04 | +0.12 | 0/3 | 0.50 | **2/6** |
| SMI proxy 6m change > 0 | 0.58 / 0.59 | 86% | 57% | −0.10 | +0.03 | +0.05 | 1/3 | 0.68 | **3/6** |

- **Real but blunt predictive content.** An AUC of 0.61 on both indices is the highest
  for any single vote so far, level with vol targeting. A falling proxy does precede
  large drawdowns more often than chance.
- **It is a bad switch.** It is off 58% of the time and uncorrelated with trend
  (corr −0.09). Its 79% warning rate mostly comes from being off so often. Mixed 50/50 with
  trend, it lowered Sharpe in the unseen 1972–86 period (0.31 → 0.10) and in 1987–2004.
  It helped only after 2005, the same post-2005-only pattern that sank credit spreads.
- **Results depend on the source.** On NDX 1993–2004, mean(trend, SMI > 12m MA) against
  trend alone:

  | Source | Δ Sharpe, 1993–2004 | Δ Sharpe, 2005–26 |
  |---|---|---|
  | SPY | +0.15 | +0.13 |
  | ^IXIC | +0.05 | +0.12 |
  | ^DJI | **−0.22** | +0.07 |

  A signal whose sign flips with the price feed can't be depended on. The clean SPY
  version is encouraging but starts in 1993 and can't be checked on 1972–86.

**As a 4th vote in suite v1** (NDX, volatility-scaled, in-sample):

| | 1987–2004 Sharpe / Max DD | 2005–26 Sharpe / Max DD | 1987–2026 Sharpe / Max DD | Avg exposure |
|---|---|---|---|---|
| Trend only | 0.58 / −29% | 0.61 / −25% | 0.58 / −29% | 75% |
| Live: FCI AND trend | 0.56 / −24% | 0.71 / −25% | 0.63 / −25% | 58% |
| Suite v1 | **0.61** / −25% | 0.79 / −33% | **0.69** / −33% | 71% |
| Suite v1 + SMI | 0.57 / −23% | **0.80** / −28% | 0.68 / −28% | 63% |

Adding the SMI cuts the worst drawdown by about 5 points by holding less (63% against
71%), and gives up 1.1% a year of return. The Sharpe ratio doesn't improve: block
bootstrap P(better) is 0.48, a coin flip.

**Current reading (November 2026):** every proxy version is **off**. The 3-month change
is −0.14 on ^IXIC, and SPY, QQQ and ^DJI agree. Intraday sessions have been weak against
the overnight gaps, in line with the defensive trend and FCI readings. This is context
only.

## Caveats
- The true SMI was not tested. A paid SMI history could behave differently, but there is
  no free way to check it, and vendor histories of a practitioner index can't be audited
  for look-ahead or later redefinition.
- Overnight returns now include futures and after-hours trading. The open-versus-close
  split means something different after the late 1990s than before.
- 14 drawdown episodes since 1972: wide error bands, as with every vote.

## Recommendation
- **Do not add the SMI (true or proxy) to the model or the suite.** It fails the
  unseen-period, plateau and bootstrap checks, and its result depends on the data feed.
- **No dashboard panel either.** A display-only panel would still need a daily
  intraday-capture job and couldn't be validated. The vote that carries similar
  information, realised-volatility scaling, is already in suite v1.
- **Possible retest:** if the owner obtains a long, documented intraday history (for
  example a paid Norgate or TickData subscription), rerun `smi.py` with the true
  first-30-minutes and last-hour construction. Open as a new backlog item only then.

## Implementation spec
None (rejected).

Code and output: `research/scripts/2026-12-16-smart-money-index/` (`smi.py`,
`scorecard.csv`, `robustness.csv`, `suite.csv`, `details.txt`).
