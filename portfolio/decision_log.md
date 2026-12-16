# Decision log

Standing preference (2026-12-16): risk-off money sits in the brokerage's high-interest
cash account, not in bonds or a T-bill ETF.

One entry per decision, newest first. The **research view** is written by the
investment-researcher agent. The **decision** is the owner's.

Template:

```
## YYYY-MM-DD: <SYMBOL> <action: buy/sell/trim/add/hold/set-rule>
- Research view: <summary + link to research/notes/...>
- Signal state: <dashboard readings at the time>
- Decision: <what was done, size, price>
- Invalidation / review trigger: <what would change the decision, and when to review>
```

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
