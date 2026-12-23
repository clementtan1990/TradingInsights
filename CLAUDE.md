# TradingInsights

A personal research repo that turns trading ideas into tested, dashboard-backed
evidence for decisions in one personal investment account.

## The account (source of truth: `portfolio/holdings.yml`)

- **QQQ, 50 shares**: the core long-term holding. The goal is to **keep long-term
  exposure and manage it tactically** (scale up or down) using leading or
  well-evidenced market indicators. This is not a plan to trade in and out.
- **BYD, 200 shares**: bought on a whim, with no thesis yet. It needs a hold,
  trim or exit decision backed by a written thesis and explicit exit triggers.

All decisions are recorded in `portfolio/decision_log.md`.

## Layout

| Path | What it is |
|---|---|
| `paulsenFCI.py` | Entry point that builds the dashboard |
| `insights/` | `config.py` (series, release lags, thresholds, costs), `data.py` (FRED download, month-end panel), `signals.py` (Paulsen 8-component FCI), `votes.py` (indicator votes, suites, append-only shadow log), `backtest.py` (overlay strategies, metrics), `charts.py` (dashboard charts), `report.py` (HTML) |
| `tests/` | pytest suite, runs offline |
| `docs/` | GitHub Pages output (`index.html`, `assets/*.png`, `data/*.csv`). **Generated: do not hand-edit** |
| `.github/workflows/monthly_dashboard.yml` | Rebuilds `docs/` on the 3rd US trading day of each month (`insights/schedule.py`) (needs the `FRED_API_KEY` secret) and pushes to `main` |
| `research/` | `PROTOCOL.md` (how indicators are tested and adopted), `scorecard.md` (every candidate tested), `lib/harness.py` (standard evaluation), notes, backlog, scripts |
| `portfolio/` | Holdings and the decision log |

## Agents (`.claude/agents/`)

- **investment-researcher**: proposes and tests ideas, reviews positions and writes
  notes in `research/notes/` plus the "Research view" section of the decision log.
  It does not edit production code.
- **dashboard-implementer**: turns an *accepted* research note into code in
  `paulsenFCI.py` (or new modules) and the dashboard. It does not change model logic
  without a note behind it.

Goal: a suite of reliable, systematic monthly indicators ("votes") combined into one
QQQ exposure. See `research/PROTOCOL.md`.

**Live rule: suite v2** (owner decision 2026-12-24): three equal families, price (10-month trend),
policy (FCI below 6, real policy rate below 2%) and markets (10y-3m curve positive, Chicago Fed NFCI
below 0), times the vol scaler, rounded to 0/33/67/100% QQQ. It replaced "FCI AND trend".

Workflow: idea → `research/backlog.md` → researcher writes a note with a verdict
(`adopt` / `reject` / `needs-more-data`) → user approves → implementer builds it,
links the note in the commit message and moves the backlog item to Done.

## Rules for any model change

1. **No look-ahead.** Macro data is released with a lag (CPI about 2 weeks, M2 about
   4 weeks, Treasury statement about 8 business days, and it is revised). A signal
   dated month *t* may only use data actually published by the time the trade is
   made. Prefer ALFRED vintages or explicit release-lag shifts.
2. **No forward-filled "latest month".** Do not treat a month as data when it is
   only a copy of the previous month.
3. Cash earns T-bills (FRED `TB3MS`), not 0%. Report results net of a cost
   assumption.
4. Every new rule is compared with **buy-and-hold** and **10MMA trend alone**. A
   new indicator must beat the simpler rule out of sample, not only in sample.
5. Report CAGR, vol, Sharpe (excess of T-bills), max drawdown, time in market,
   number of switches, and a pre/post split (e.g. before and after 2005) or a
   walk-forward test.
6. Keep parameters few and round. Show sensitivity across a neighbourhood of
   values (a plateau, not a spike).

## Dev

```bash
pip install -r requirements.txt pytest
python -m pytest -q
python paulsenFCI.py   # uses FRED_API_KEY if set, else FRED's keyless CSV download
```

The keyless download needs `fred.stlouisfed.org` to be reachable (it is allowed in
the "TradingInsights" cloud environment). Run local builds in a scratch copy. The
workflow is the only writer of `docs/` on `main`.

`docs/data/shadow_log_v2.csv` (QQQ suite v2, the live rule) is the forward (out-of-sample) record. The build appends
one row per new signal month. `docs/data/shadow_log.csv` (suite v1) was frozen on 2026-12-24 and is
no longer appended. Both are append-only history: never edit, regenerate or delete them.

The account trades the Nasdaq-100 only (owner decision 2026-12-24). The VWRA model was built and
then dropped; its research notes stay in `research/notes/` for reference.

Nothing in this repo is licensed financial advice. It supports the owner's own
decisions.
