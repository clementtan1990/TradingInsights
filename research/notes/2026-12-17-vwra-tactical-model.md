# VWRA tactical model: does the QQQ framework carry over to global equities?

- Date: 2026-12-17
- Author: investment-researcher
- Backlog item: #23
- Verdict: **adopt** the 10-month trend on MSCI ACWI as the VWRA rule; **shadow-track** suite v1 (global)

## Question
VWRA (Vanguard FTSE All-World UCITS ETF, USD, accumulating, LSE) is the natural global core
for a Singapore-based investor: Irish-domiciled, 15% dividend withholding instead of 30%, and
outside US estate tax. Can it be managed tactically like QQQ? Which rule, and does the QQQ suite
help or hurt on a global index?

## Data
- **Signal index:** MSCI ACWI price index in USD (`^892400-USD-STRD`, Yahoo, daily from 1988).
  VWRA tracks FTSE All-World, which moves almost identically: monthly returns correlate 0.99
  with MSCI ACWI since VWRA's launch (July 2019).
- **Unseen period:** MSCI World (`^990100-USD-STRD`, developed markets only, daily from 1972)
  for 1972–87, before ACWI exists.
- Cash 3-month T-bills (TB3MS), cost 0.10% per switch, month-end signal held the next month.
  The FCI uses the production pipeline (release-lagged). Prices exclude dividends, so
  buy-and-hold is understated by about 2% a year against cash.

## Method
The QQQ rules with **unchanged parameters** (nothing re-tuned for VWRA): 10-month trend,
FCI < 6, 10y-3m curve > 0, volatility scaler min(1, 20% / realised vol), and suite v1 =
mean(FCI, trend, curve) × vol scaler. Sensitivity grid: trend 8/10/12 months × vol target
12/15/20%. Block bootstrap (24-month blocks) for Sharpe differences against trend alone.

## Results
Sharpe (excess of T-bills) / worst drawdown:

| Rule | World 1972–87 (unseen) | ACWI 1988–2004 | ACWI 2005–26 | ACWI 1988–2026 |
|---|---|---|---|---|
| Buy & hold | 0.07 / −43% | 0.15 / −48% | 0.36 / −56% | 0.27 / −56% |
| **Trend only (10m)** | **0.29 / −19%** | **0.22 / −25%** | 0.47 / −17% | **0.36 / −25%** |
| Trend × vol scaler | 0.29 / −19% | 0.22 / −25% | 0.46 / −17% | 0.35 / −25% |
| mean(trend, curve) × vol | 0.41 / −19% | 0.22 / −27% | 0.43 / −30% | 0.33 / −30% |
| FCI AND trend (QQQ live rule) | – | 0.13 / −25% | 0.49 / −16% | 0.34 / −25% |
| Suite v1 (global) | – | 0.18 / −29% | 0.47 / −36% | 0.34 / −36% |

- **Trend alone is the robust choice.** It beats buy-and-hold in every period, including the
  unseen 1972–87 developed-market data, and cuts the worst drawdown from −56% to −25%.
- **Nothing beat it reliably.** Suite v1 transplanted from QQQ trails trend on Sharpe (block
  bootstrap P(better) 0.40) and has a deeper worst drawdown (−36%, in 2008–09), because its
  other votes keep part of the position invested when trend is off. The QQQ live rule (FCI AND
  trend) loses before 2005 and wins slightly after: the same pattern as on the Nasdaq.
- **The volatility scaler is nearly inert on global equities.** ACWI's volatility is rarely
  above 20%, so it binds only in crises and changes nothing on average (P(better) 0.00 at a
  tiny negative difference, from the extra switches).
- **Vote diagnostics on ACWI since 1988** (chance of a 20%+ fall within 12 months, base rate 11%):
  trend 7% on vs 21% off (AUC 0.65); FCI 9% vs 18% (AUC 0.58); curve and vol scaler no skill
  (AUC 0.50).
- **Sensitivity:** 10 months is a reasonable middle. 12 months is better before 2005 (0.33)
  and worse after (0.40); 8 months fails before 2005 (0.07). Pooled 1988–2026 all three are
  0.33–0.37, a plateau.

## Caveats
- With dividends, buy-and-hold improves by about 2% a year against every rule's cash months;
  the rules' advantage is drawdown control, not return.
- 1988–2004 includes Japan's long bear market (a large part of ACWI then), which flatters trend
  following. The 1972–87 test is developed markets only.
- Trend following lags at turns: at worst −25% before it gets out, and it re-enters late after
  V-shaped recoveries (2020).

## Implementation (built 2026-12-17)
- `insights/vwra.py`, second page `docs/vwra.html`, linked from the main page.
- Live VWRA rule: VWRA when MSCI ACWI closes the month above its 10-month average, else the
  high-interest cash account. Shown with a "rule + 50% core" variant for an owner who wants to
  keep a permanent stake.
- Suite v1 (global) recorded forward only, in an append-only log
  `docs/data/shadow_log_vwra.csv`; returns use VWRA's own price with dividends.
- If the Yahoo download fails, the page says so and the QQQ build carries on.

Code: `research/scripts/2026-12-17-vwra-model/vwra.py` (outputs `periods.csv`, `votes.csv`,
`sensitivity.csv`, `bootstrap.csv`).
