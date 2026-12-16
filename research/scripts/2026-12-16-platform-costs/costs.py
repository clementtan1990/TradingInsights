"""Annual cost model: tactical QQQ overlay vs suite v1 vs RAAM, on Syfe Brokerage vs FSMOne.
Fee inputs as researched 2026-12-16 (see the note for sources and confidence)."""
import json, os
import pandas as pd
q = json.load(open(os.path.expanduser("~/.cache/tradinginsights/yahoo/QQQ.json")))["chart"]["result"][0]
qqq_px = [x for x in q["indicators"]["quote"][0]["close"] if x is not None][-1]
print(f"QQQ last close: {qqq_px:.2f}  -> 50 shares = USD {50*qqq_px:,.0f}")

PLATFORMS = {
    # commission per order (USD), % component, FX % on SGD<->USD, notes
    "Syfe Brokerage (US-listed ETFs)": dict(flat=0.0, pct=0.0, fx=0.0012),
    "FSMOne (US-listed ETFs)":         dict(flat=3.80, pct=0.0, fx=0.0065),   # FX ~0.5-0.8% (third-party), midpoint
}
SEC_FEE = 0.0000278  # on sells only (SEC Section 31, approx)
STRATS = {
    # orders/yr, one-way turnover/yr (fraction of portfolio traded per side), spread cost % per side
    "Live QQQ overlay (FCI AND trend)":    dict(orders=1.75*2, turnover=1.75, spread=0.0002),   # ~70 switches/40y; each switch = 1 order QQQ<->T-bill ETF, 2 orders incl. the T-bill leg
    "Suite v1 (10% steps, QQQ + T-bill ETF)": dict(orders=8*2, turnover=2.5, spread=0.0002),   # est. ~8 rebalances/yr after 10% rounding
    "RAAM (12-ETF rotation)":              dict(orders=36, turnover=3.84*2, spread=0.0006),       # ~3 orders/month, 32%/month one-way
}
rows = []
for size in (35_000, 100_000):
    for p, f in PLATFORMS.items():
        for s, g in STRATS.items():
            commission = g["orders"] * f["flat"]
            traded = g["turnover"] * size              # USD traded per year (both sides counted in turnover for RAAM)
            spread = traded * g["spread"]
            sec = traded / 2 * SEC_FEE
            fx_once = size * f["fx"]                     # one-time SGD->USD on funding (rebalancing stays in USD)
            total = commission + spread + sec
            rows.append(dict(size=size, platform=p, strategy=s, orders_yr=g["orders"], commission=commission, spread=round(spread),
                             annual_usd=round(total), annual_pct=total / size, fx_one_time_usd=round(fx_once)))
df = pd.DataFrame(rows)
pd.set_option("display.width", 220)
df["annual_pct"] = (df.annual_pct * 100).round(3).astype(str) + "%"
print(df.to_string(index=False))
