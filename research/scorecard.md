# Indicator scorecard

A living record of **every** candidate run through `research/lib/harness.py` under
`research/PROTOCOL.md`, failures included. Newest batch first. Re-run the full
scorecard yearly.

Status: `anchor` (live, robust) · `live` (in the current rule) · `candidate`
(display-only and shadow-tracked) · `rejected`

## Strategy validations (whole published strategies, not single votes)

| Strategy | Source | In-sample claim | Replicated in-sample (net) | After publication | Verdict |
|---|---|---|---|---|---|
| Ranked Asset Allocation Model (RAAM), 7Twelve ETF rotation | Giordano (2018), Dow Award | Sharpe 1.94, ~16%/yr (gross, partly synthetic data) | Sharpe 1.01, 9.5%/yr, -13% DD | **Sharpe 0.22, 4.2%/yr** (2017-26) vs QQQ 0.80, 18.2%/yr | rejected; keep the risk-off-destination idea (#16). Note: `notes/2026-12-16-raam-ranked-momentum.md` |
| VWRA tactical model (global equities): 10m trend on MSCI ACWI vs the QQQ suite, unchanged parameters | this repo | – | Trend: Sharpe 0.36, −25% DD vs B&H 0.27, −56% (ACWI 1988–2026); helps in unseen World 1972–87 | forward record from 2026-11 | **adopted** (trend); suite v1 global shadow only. Note: `notes/2026-12-17-vwra-tactical-model.md` |
| Dual momentum (Antonacci GEM): US vs World 1973–2026; SPY vs EFA 2002–26 | Antonacci (2014) | – | 1973–2026 Sharpe 0.44 vs trend-on-World 0.34 (boot 0.85), but the gain is all 1988–2004; loses to trend 1973–87, 2005–26 and in the ETF test (0.61 vs 0.70) | – | rejected as VWRA rule. Note: `notes/2026-12-17-valuation-and-dual-momentum.md` |

## Valuation (2026-12-17): Paulsen's "Troubling Trio" and CAPE, real-time fits
Note: `notes/2026-12-17-valuation-and-dual-momentum.md`. ΔSharpe = mean(trend, vote) minus trend, S&P 500 periods.

| Candidate (default) | Source | AUC (20% fall, 12m) / rank corr 60m | Time off | ΔSharpe SPX 72–86 | SPX 87–04 | SPX 05–26 | NDX 87–26 | ACWI 88–26 | Plateau | Boot P | As 4th vote in suite v1 (NDX) | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Real price vs real-time log trend < +30% | Paulsen | 0.61 / −0.17 | 47% | −0.14 | +0.22 | +0.01 | +0.18 | 0.00 | 3/3 | 0.48 | +0.08 / 0.00 (88–04 / 05–26), boot 0.96 | rejected standalone |
| Real EPS vs trend < +30% (lag 6m) | Paulsen | 0.55 / −0.28 | 36% | −0.14 | +0.05 | −0.04 | +0.02 | −0.03 | 0/3 | 0.17 | – | rejected |
| Household equity share < real-time avg + 15 pts | Paulsen; "AIEQ" literature | **0.66 / −0.28** | 10% | −0.14 | +0.08 | +0.05 | +0.12 | +0.02 | 0/3 | 0.53 | +0.05 / +0.03, boot 0.98 | rejected standalone |
| CAPE < 80th real-time percentile | Shiller | 0.56 / −0.18 | 52% | −0.14 | +0.01 | −0.03 | +0.01 | −0.06 | 0/3 | 0.14 | – | rejected |
| **Trio: 2 of the 3 Paulsen votes on** | Paulsen | – | 27% | −0.14 | +0.04 | +0.08 | +0.08 | +0.01 | 1/3 | 0.39 | **+0.04 / +0.03, max DD −31% vs −33%, boot 0.85, grid 2/3** | **candidate: shadow-track as suite v2** |

All five read "off" in November 2026. In 1972–86 none was ever stretched, so the 50/50 mix only diluted trend.

## Single tests (2026-12-16)

| Candidate (default) | Source | AUC NDX / COMP | Warned | Time off | ΔSharpe COMP 72–86 (unseen) | ΔSharpe NDX 87–04 | ΔSharpe NDX 05–26 | Plateau | Boot P | Checks | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Smart Money Index, daily proxy (intraday − overnight) > 12m MA | Elgin / Hays; Lou, Polk & Skouras (2019) | 0.61 / 0.61 | 79% | 58% | −0.21 | −0.04 | +0.12 | 0/3 | 0.50 | 2/6 | rejected: true SMI untestable (free intraday history ≤ 2 yrs); proxy flips sign by data source. Note: `notes/2026-12-16-smart-money-index.md` |
| Smart Money Index proxy, 6m change > 0 | as above | 0.58 / 0.59 | 86% | 57% | −0.10 | +0.03 | +0.05 | 1/3 | 0.68 | 3/6 | rejected |

## Batch 1 (2026-12-16): literature classics
Note: `notes/2026-12-16-indicator-suite-batch1.md`. Code:
`scripts/2026-12-16-indicator-batch1/`.

ΔSharpe = Sharpe of mean(trend, candidate) minus Sharpe of trend alone, in each period.
"Warned" = share of 20%+ drawdowns since 1972 where the vote was off at the peak or
within 3 months after it.

| Candidate (default) | Source | AUC NDX / COMP | Warned | Time off | ΔSharpe COMP 72–86 (unseen) | ΔSharpe NDX 87–04 | ΔSharpe NDX 05–26 | Plateau | Boot P | Checks | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **10MMA trend** (baseline) | Faber (2007) | 0.55 / – | – | 25% | Sharpe 0.33 vs B&H 0.07 | 0.58 vs 0.46 | 0.61 vs **0.70** | MA 6/10/12 ok, **8 fails** | – | – | **anchor** |
| Volatility targeting, 20% / 1m realised vol | Moreira & Muir (2017) | **0.63 / 0.58** | 29% | 8% | −0.15* | +0.03 | +0.13 | 2/3 | 0.56 | 4/6 | candidate |
| Yield curve 10y−3m > 0 | Estrella & Mishkin (1998) | 0.54 / **0.59** | 21% | 13% | **+0.02** | +0.04 | +0.04 | 2/3 | 0.68 | 3/6 | candidate |
| Time-series momentum, 12m | Moskowitz, Ooi & Pedersen (2012) | 0.53 / 0.52 | 43% | 23% | −0.01 | +0.02 | +0.08 | 2/3 | 0.62 | 3/6 | rejected: redundant with trend |
| Paulsen FCI < 6 | Paulsen | 0.51 / 0.50 | 50% | 23% | −0.15 (48m only) | −0.01 | **+0.22** | 2/3 | 0.86 | 2/6 | live (legacy) |
| Initial claims ≤ 12m avg (lag 1) | Conference Board LEI | 0.57 / 0.54 | 43% | 37% | −0.22 | +0.11 | +0.02 | 0/3 | 0.46 | 2/6 | rejected |
| Unemployment ≤ 12m avg (lag 1) | growth-trend timing | 0.53 / 0.52 | 43% | 35% | −0.14 | −0.02 | +0.06 | 0/3 | 0.36 | 0/6 | rejected |
| Sahm rule real-time < 0.5 (lag 1) | Sahm (2019) | 0.49 / 0.48 | 14% | 21% | −0.29 | −0.01 | +0.11 | 0/3 | 0.19 | 0/6 | rejected: too late |
| Credit Baa−10y ≤ 12m avg (monthly avg) | Gilchrist & Zakrajšek (2012), proxy | 0.56 / 0.52 | **71%** | 45% | −0.26 | −0.10 | +0.08 | 0/3 | 0.14 | 0/6 | rejected for now (retest with EBP, #12) |

\* Volatility targeting was almost inactive in 1972–86 (99.5% average exposure), so a
50/50 mix with trend mainly diluted trend there. Used as a multiplier on trend it is
neutral in that period (Sharpe 0.326 vs 0.325). See the note.

No candidate reached the adopt bar of at least 5 of 6 checks.

## FCI methodology match (2026-12-23)

| Candidate | AUC NDX / COMP | dSharpe 72-86 / 87-04 / 05-26 (mean with trend) | Plateau | Boot P | Checks | Verdict | Note |
|---|---|---|---|---|---|---|---|
| Paulsen FCI, 1970 method (< 6) | 0.51 / 0.55 | -0.03 / -0.01 / +0.22 | 2/3 | 0.84 | 2 of 6 | adopt as method; as live-rule veto: 72-86 Sharpe 0.49 vs trend 0.33 | [note](notes/2026-12-23-fci-methodology-match.md) |

## Batch 3: stress and real rates (2026-12-23)

| Candidate | AUC NDX / COMP | dSharpe 72-86 / 87-04 / 05-26 | Plateau | Boot P | Checks | Verdict |
|---|---|---|---|---|---|---|
| Real policy rate level (< 2%) | 0.62 / 0.62 | +0.19 / -0.07 / +0.09 | 3/3 | 0.88 | 4/6 | suite v2 candidate |
| Real policy rate vs 60m avg | 0.61 / 0.67 | +0.25 / -0.10 / -0.01 | 3/3 | 0.75 | 3/6 | reject |
| Chicago Fed NFCI level (< 0) | 0.54 / 0.60 | -0.04 / -0.07 / +0.14 | 3/3 | 0.61 | 1/6 | suite v2 candidate (in suite only) |
| NFCI trend (12m) | 0.55 / 0.58 | +0.07 / -0.22 / +0.18 | 1/3 | 0.61 | 2/6 | reject |
| Adjusted NFCI level | 0.58 / 0.59 | -0.18 / -0.03 / +0.12 | 1/3 | 0.54 | 1/6 | reject |
| NFCI credit subindex trend | 0.55 / 0.57 | +0.01 / -0.13 / +0.11 | 1/3 | 0.58 | 2/6 | reject |
| Baa-Aaa default spread trend | 0.55 / 0.51 | -0.26 / -0.01 / +0.06 | 0/3 | 0.24 | 1/6 | reject |
| SLOOS C&I standards (< 20%) | 0.54 / 0.55 | n/a / +0.13 / +0.05 | 3/3 | 0.80 | 4/6 | needs-more-data (from 1990) |
| Excess bond premium level (< 0.25) | 0.61 / 0.57 | -0.11 / +0.08 / +0.09 | 3/3 | 0.83 | 5/6 | reserve credit vote |
| Excess bond premium trend | 0.52 / 0.54 | +0.01 / -0.07 / +0.10 | 2/3 | 0.61 | 2/6 | reject |

Note: [stress-candidates](notes/2026-12-23-stress-candidates.md)

## Graduated trend + FCI rules (2026-12-23)

| Rule | 72-86 / 87-04 / 05-26 Sharpe | Worst DD (87-26) | Verdict |
|---|---|---|---|
| A: trend off -50%, FCI also off -50% (look-back 1/6/12/18m) | 0.19-0.24 / 0.56-0.62 / 0.70-0.75 | -38% to -55% | reject |
| B: 0% only when both off (look-back 1/6/12/18m) | 0.06-0.14 / 0.48-0.62 / 0.72-0.79 | -50% to -76% | reject |

Note: [graduated-rules](notes/2026-12-23-graduated-rules.md)

## Look-back and Main Street Meter (2026-12-24)

| Candidate | Result | Verdict |
|---|---|---|
| FCI look-back (6/12/18m) in live rule, suite v1, suite v2 | helps 1987-2004 only; hurts 1972-86 and 2005-26 in every rule | reject |
| Main Street Meter, off in real-time top quintile | AUC 0.64 / 0.58; 1 of 6 checks; cuts suite v2 Sharpe in all periods | reject as overlay; long-horizon context |
| Main Street Meter trend (12m) | 1 of 6 checks | reject |

Note: [attribution-and-main-street-meter](notes/2026-12-24-attribution-and-main-street-meter.md)
| 2026-12-24 | Daily-refreshed signals (trend daily, macro votes on release day, daily FCI) | timing | reject | Monthly suite v2 Sharpe 0.70 / -31% / 3.1 trades vs daily 0.65-0.67 / -36% / 8-12 trades; fast trend exit adds nothing inside the suite | daily-signals |
