# Implementation costs: Syfe Brokerage vs FSMOne

- Date: 2026-12-16
- Author: investment-researcher
- Question: what does it cost to run (a) the live QQQ overlay, (b) the proposed suite
  v1 and (c) RAAM on Syfe or FSMOne, and is either practical?
- Verdict:
  - **Both platforms can run the QQQ overlay or suite v1 for well under 0.25% a year.**
  - **Syfe Brokerage is cheaper** (about 0.04–0.05% a year, plus a smaller FX cost).
  - RAAM costs 0.5–0.9% a year, a fifth of its post-publication return or more, and
    stays rejected.
  - The bigger cost lever is **tax structure** (US-listed vs Irish UCITS). Trading fees
    matter less.

Code and output: `research/scripts/2026-12-16-platform-costs/`. Fee data from web
research on 2026-12-16, with confidence noted. **Check the live fee schedule in each
app before trading. Several sources conflict.**

## Fee inputs
| Item | Syfe Brokerage | FSMOne (FSM Global) | Confidence |
|---|---|---|---|
| US-listed ETF commission | **USD 0** since 31 Aug 2026 (tier allowance removed). SEC/TAF regulatory fees on sells still apply | **USD 3.80 flat** per ETF order (US stocks 0.08%, min USD 3.80) | Syfe: high (help centre). FSMOne: medium (Jan-2025 press release; some reviews say 0.12%) |
| SGD↔USD conversion | **~0.12%** (help centre) | **~0.5–0.8%** (third-party review) | Syfe: high. FSMOne: low (not from FSMOne) |
| LSE (UCITS) buys | Scheduled buys: **commission-free until 31 Dec 2026**, **executed weekly (Tuesdays)**. Real-time from 0.02% | 0.15%, min GBP 15 (single source). Buy fee waived in a Regular Savings Plan | Syfe: medium. FSMOne: low |
| LSE sells | 0.02–0.04% by tier, min about USD 0.99–1.99 | 0.15%, min GBP 15 (single source) | medium / low |
| Platform / custody fee | None | None | medium |

## Annual running cost (trading only, USD in USD; excludes fund TER and tax)
Assumptions:
- Rebalancing happens in USD, so FX is paid once on funding.
- Spread is 0.02% per side for QQQ and a T-bill ETF, and 0.06% for the 12-ETF RAAM
  universe.
- Trade counts come from the backtests:
  - live overlay: about 1.75 switches a year, each 2 orders;
  - suite v1 with 10% steps: about 8 rebalances a year, each 2 orders (estimate);
  - RAAM: about 3 orders a month.

| Strategy | Syfe, USD 35k | FSMOne, USD 35k | Syfe, USD 100k | FSMOne, USD 100k |
|---|---|---|---|---|
| Live QQQ overlay (FCI AND trend) | USD 13 (0.04%) | USD 26 (0.08%) | USD 37 (0.04%) | USD 51 (0.05%) |
| Suite v1 (QQQ + T-bill ETF, 10% steps) | USD 19 (0.05%) | USD 80 (0.23%) | USD 53 (0.05%) | USD 114 (0.11%) |
| RAAM (12-ETF rotation) | USD 165 (0.47%) | USD 302 (0.86%) | USD 471 (0.47%) | USD 608 (0.61%) |
| One-time FX to fund (SGD→USD) | USD 42 | USD 228 | USD 120 | USD 650 |

(Current QQQ holding: 50 shares × USD 631.80 = about USD 31.6k.)

- **The backtests are conservative on costs.** They charge 0.10% per side, while real
  Syfe US costs are about 0.02–0.03% per side (spread plus SEC fee). Costs do not
  change any conclusion for the QQQ strategies.
- On FSMOne the **flat USD 3.80** matters for small, frequent orders: 10% steps of a
  USD 35k account are USD 3.5k trades, so about 0.1% per trade. Its **FX spread**, if
  the third-party figure is right, is the largest single cost. Fund in USD, or convert
  once and keep a USD balance.

## Structure matters more than fees (non-US investor)
| | US-listed (QQQ or QQQM; T-bill ETF such as SGOV or BIL) | Irish UCITS on LSE (Nasdaq-100 UCITS, accumulating; e.g. a 0–1y Treasury UCITS for risk-off) |
|---|---|---|
| Dividend withholding | 30% on distributions. QQQ yields about 0.5–0.6%, so about 0.15–0.2% a year drag. T-bill ETF income is often largely exempt as interest-related dividends, but check | 15% at fund level on US dividends, about 0.08% drag. Accumulating, so nothing is paid to you |
| US estate tax | **Applies to US-situs assets above USD 60k** for non-resident aliens (up to 40%) | Not US-situs |
| Fund fee | QQQ 0.20%, QQQM 0.15% | Nasdaq-100 UCITS typically about 0.20–0.33% (check the specific fund) |
| Execution for a monthly signal | Real-time on Syfe or FSMOne | Syfe scheduled buys run **weekly**, adding up to a week of lag. That is acceptable for a monthly signal, and sells are same-day market-on-close. FSMOne's LSE fees (min GBP 15) are poor for frequent small trades |

Net: UCITS roughly breaks even on running cost (lower withholding, higher fee). Its
real value is **removing the US estate-tax exposure** once US-situs holdings pass about
USD 60k. Check availability of the specific Nasdaq-100 and T-bill UCITS funds on the
platform. Not personal tax advice: confirm with a tax professional.

## Practical setup (if the owner adopts a tactical rule)
- **Instruments:** QQQ (or QQQM / Nasdaq-100 UCITS) for risk-on. For risk-off, a T-bill
  ETF (SGOV/BIL, or a 0–1y Treasury UCITS) rather than idle cash, so the risk-off sleeve
  earns T-bill yield as the backtests assume.
- **Cadence:** the dashboard rebuilds on the 20th using last month's close. Act once a
  month within a few days. Round exposure to 10% steps (or 25% for a smaller account) to
  avoid tiny trades.
- **Platform choice:**
  - **Syfe** is cheaper on every line for US-listed ETFs and FX, and its UCITS route is
    usable.
  - **FSMOne** is fine for the low-frequency live overlay (about USD 26 a year). Its
    flat fee and FX spread make it worse for suite v1's more frequent steps.
  - Check custody arrangements and investor protection for US assets on either
    platform.
- **Not recommended on either:** RAAM. It has 12 tickers (some with wide spreads, such
  as IGOV, DBC and RWR), costs 0.5–0.9% a year, and was rejected on evidence anyway.

## Sources
- Syfe help centre, "How do the free monthly trades work?": https://help.syfe.com/hc/en-us/articles/48110647651737-How-do-the-free-monthly-trades-work
- Syfe help centre, funding currencies / FX ~0.12%: https://help.syfe.com/hc/en-us/articles/47635618520857-What-currencies-can-I-use-to-fund-my-Syfe-portfolio
- Syfe help centre, other fees: https://help.syfe.com/hc/en-us/articles/360056400313-Are-there-any-other-fees-apart-from-Syfe-s-management-fee
- Syfe help centre, LSE trading: https://help.syfe.com/hc/en-us/articles/55084554373657-How-does-trading-on-the-London-Stock-Exchange-LSE-work-on-Syfe
- Syfe LSE page: https://www.syfe.com/brokerage/lse ; Syfe pricing: https://www.syfe.com/pricing
- Syfe Magazine, ETF platforms: https://www.syfe.com/magazine/best-etf-trading-platforms-singapore-fees-ucits-etfs-markets-24-5-trading/
- iFAST/FSMOne press release (flat ETF fee, Jan 2025): https://www.ifastcorp.com/ifastcorp/mediahubcontent/1356/en/FSMOne%20flat%20ETF%20processing%20fee%20vFinal%2024012025.pdf
- FSMOne article, flat ETF fee: https://secure.fundsupermart.com/fsm/article/view/rcms315162/invest-in-etfs-at-a-flat-fee-on-fsmone-s-3-80-for-sgx-us-3-80-for-us-exchanges-and-hk-38-for-hkex
- The Kopi Notes, FSMOne fees 2026: https://thekopinotes.com/articles/digital-banks/fsmone-fees-singapore-2026-2/
- The Kopi Notes, Syfe Brokerage review 2026: https://thekopinotes.com/articles/digital-banks/syfe-brokerage-review-2026/
- Wise, FSMOne review: https://wise.com/sg/blog/fsmone-review
