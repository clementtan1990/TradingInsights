# Decision log

Standing preference (2026-12-16): risk-off money sits in the brokerage's high-interest
cash account, not in bonds or a T-bill ETF.

One entry per decision, newest first. The **research view** is written by the
investment-researcher agent. The **decision** is the owner's.

Template:

```



## 2026-12-24: Suite v2 becomes the live rule
- Owner decision: suite v2 replaces "FCI AND trend" as the live rule for QQQ exposure. Signal Nov 2026
  -> **33% QQQ for Dec 2026** (price off; policy 1/2; markets 2/2; vol scaler 0.42).
- Evidence: `research/notes/2026-12-23-stress-candidates.md`, `2026-12-24-attribution-and-main-street-meter.md`.
  NDX 1987-2026 in-sample backtest: 12.5% CAGR, Sharpe 0.69, worst drawdown -27% (retired rule 11.4%,
  0.63, -25%; trend only 12.1%, 0.57, -29%; buy and hold 13.9%, 0.55, -81%). Composite 1973-86 (before
  the Nasdaq-100 existed): Sharpe 0.38 vs trend 0.33.
- Research view: the forward record has one month. The evidence is mostly in-sample, and the NFCI is
  re-estimated over history, so expect live results to be weaker than the backtest. Review after 12
  logged months against trend only and buy and hold.
- Practice: rebalance once a month on the 3rd US trading day; about 3-4 changes a year, in thirds;
  risk-off money in the brokerage cash account.
## 2026-12-24: Scope: Nasdaq only
- Owner decision: the account trades the Nasdaq-100 (QQQ) only. The VWRA model and page are dropped
  (never published; research notes kept). Position sizing of a core (e.g. by the Main Street Meter) is
  deferred until conviction is higher.
- Suite v2 (three families in thirds, with the vol scaler) is built for shadow tracking.
## 2026-12-23: Research view: stress indicators and FCI method
- FCI rebuilt to Paulsen's published method (`research/notes/2026-12-23-fci-methodology-match.md`):
  November reads 6.33 (was 6.00), still restrictive. From 1970, the live rule (FCI AND trend) beat
  trend alone on the unseen 1972-86 period (Sharpe 0.49 vs 0.33).
- Stress check (`research/notes/2026-12-23-stress-candidates.md`): real policy rate 1.0% (below 2%),
  Chicago Fed NFCI -0.43 (looser than average), excess bond premium -0.07. Credit and real rates do not
  confirm stress. Candidate suite v2 (adds real rate and NFCI to suite v1) reads about 30% QQQ,
  against 10% for suite v1 and 0% for the live rule.
- Decision: pending (owner). Suite v2 shadow tracking awaits approval.
## YYYY-MM-DD: <SYMBOL> <action: buy/sell/trim/add/hold/set-rule>
- Research view: <summary + link to research/notes/...>
- Signal state: <dashboard readings at the time>
- Decision: <what was done, size, price>
- Invalidation / review trigger: <what would change the decision, and when to review>
```

## 2026-12-17: QQQ / VWRA research view: valuation and dual momentum
- Research view (`research/notes/2026-12-17-valuation-and-dual-momentum.md`): all of
  Paulsen's "Troubling Trio" gauges are stretched on real-time fits. Household equity
  share is 48.9% (a record since 1952), the real S&P price is +81% above trend, real EPS
  +68%, and CAPE is at the 96th percentile. Historically this says weak 3–5 year returns,
  not an imminent fall: 12-month timing value was close to nil, and valuations stayed
  stretched through 1995–2000 and 2017–2026.
- As a 4th vote in the QQQ suite the trio helped modestly in both sub-periods (proposed
  as a shadow-tracked "suite v2"). Dual momentum did not beat trend for VWRA.
- Implication for sizing: a reason to keep the long-term core below 100% and to expect
  lower returns, not a sell signal by itself.
- Decision: pending (owner).

## 2026-12-17: VWRA set-rule (second model; not held yet)
- Research view (`research/notes/2026-12-17-vwra-tactical-model.md`): for a global core,
  hold VWRA while MSCI ACWI closes the month above its 10-month average, else the
  high-interest cash account. Since 1988 this cut the worst drawdown from −56% to −25%
  (Sharpe 0.36 vs 0.27); the QQQ suite added nothing on global equities.
- Signal state (November data, for December): ACWI 1,080 vs 10-month average 1,096
  (−1.5%), so the VWRA rule says cash; with a 50% core, 50%. Shadow suite v1 global 30%.
  Note the margin is small: a December close about 1.5% higher would flip it back on.
- Dashboard: `docs/vwra.html`.
- Decision: pending (owner). The account does not hold VWRA yet.

## 2026-12-16: QQQ signal check after the baseline fixes
- Research view: on November 2026 data the model says **Cash / defensive** for
  December. The NDX is below its 10MMA (27,065 vs 28,035) and the FCI is at 6.00,
  exactly the threshold. The trend break is the more robust half of the call. The
  FCI half depends on the corrected real-wage component and is on the threshold.
  Since 2005 the overlay halved drawdowns but cost about 3.5%/yr against
  buy-and-hold, so as a long-term holder consider scaling down (e.g. to 50%) rather
  than selling everything until graduated exposure (#3) is researched. See the
  addendum in `research/notes/2026-12-16-baseline-audit.md`.
- Robustness follow-up (`research/notes/2026-12-16-fci-robustness.md`): the FCI has
  no general crash or volatility skill but has been right in tightening-driven bear
  markets (1987, 2000, 2018, 2022). The current episode is of that type. The evidence
  base is thin (about 4 decisive episodes), so keeping a core floor is reasonable.
- Credit check (`research/notes/2026-12-16-credit-spreads.md`): the Baa–10y spread
  (1.58%) is below its 12-month average, so credit is not confirming stress. That is
  consistent with a tightening-type episode, not a credit or recession one. Credit is
  not part of the model (it failed out of sample).
- Suite check (`research/notes/2026-12-16-indicator-suite-batch1.md`): the curve vote
  is on, but November's realised volatility was about 48% (volatility scaler 0.42).
  Shadow suite v1 says about 14% exposure (57% with a 50% core). Every framework
  tested says reduce. They differ only in how much.
- Owner context (2026-12-16): the 50 QQQ shares are a partial allocation and the
  account is not fully invested, so current exposure is already below 100%.
- Signal state: FCI 6.00 (Sep–Nov), trend off, model defensive.
- Decision: pending (owner).
- Review trigger: December close back above the 10MMA, or the FCI falling below 6.

## 2026-12-16: Baseline
- Holdings: QQQ 50 sh, BYD 200 sh.
- Research view: see `research/notes/2026-12-16-baseline-audit.md`.
- Old dashboard (Oct-2026 data, before the fixes): FCI 3m avg 5.33 (< 6), NDX above its 10MMA → model said risk-on.
- Decision: pending.
