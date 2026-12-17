"""Dual momentum for the global core (Antonacci, 'Dual Momentum Investing', 2014).

Each month-end: compare 12-month returns of US and non-US equities; hold the stronger one
if it beat T-bills over the same 12 months, otherwise cash (the high-interest account).

A. Long test (1972-2026, price indices): S&P 500 vs MSCI World. No free ex-US index history
   exists before 2001, so this is 'US vs global' rather than 'US vs ex-US'.
B. Classic GEM (2002-2026, total-return ETFs): SPY vs EFA (MSCI EAFE).
Benchmarks: buy & hold, the 10-month trend on the same global index, 50/50 US + world.
"""
from common import *
pd.set_option("display.width", 250)

def tbill_12m(n=12):
    return (1 + CASH).rolling(n).apply(np.prod, raw=True) - 1

def dual(a, b, n=12, abs_filter="tbill"):
    idx = PX[a].index.intersection(PX[b].index)
    pa, pb = PX[a].reindex(idx), PX[b].reindex(idx)
    ra, rb = pa / pa.shift(n) - 1, pb / pb.shift(n) - 1
    tb = tbill_12m(n).reindex(ra.index)
    best_a = (ra >= rb)
    best = ra.where(best_a, rb)
    on = (best > tb) if abs_filter == "tbill" else pd.Series(True, index=ra.index)
    wa = (best_a & on).astype(float).where(ra.notna() & rb.notna() & tb.notna())
    wb = (~best_a & on).astype(float).where(wa.notna())
    return {a: wa, b: wb}

def report(title, rules, periods):
    out = {}
    for name, w in rules.items():
        r, p = bt(w)
        for a, b in periods:
            out[(f"{a[:4]}-{b[:4]}", name)] = stats(r, p, a, b)
    t = pd.DataFrame(out).T
    print(f"\n== {title} =="); print(t.round(3).to_string()); return t

# A. US vs world, 1972+ (start 1974 once 12m momentum and 10m trend exist on World)
A = {
    "Buy & hold World": {"WORLD": pd.Series(1.0, index=PX["WORLD"].index)},
    "Buy & hold S&P 500": {"SPX": pd.Series(1.0, index=PX["SPX"].index)},
    "Trend on World (10m)": {"WORLD": trend(PX["WORLD"])},
    "Dual momentum 12m (US vs World, T-bill filter)": dual("SPX", "WORLD", 12),
    "Relative only (no cash)": dual("SPX", "WORLD", 12, abs_filter=None),
}
for n in (6, 9):
    A[f"Dual momentum {n}m"] = dual("SPX", "WORLD", n)
# common start
st = max(pd.DataFrame(w).dropna().index[0] for w in A.values())
A = {k: {a: s.loc[st:] for a, s in w.items()} for k, w in A.items()}
tA = report("A. US (S&P 500) vs World, price indices", A, [("1973-01", "1987-12"), ("1988-01", "2004-12"), ("2005-01", "2026-12"), ("1973-01", "2026-12")])
rdm, _ = bt(A["Dual momentum 12m (US vs World, T-bill filter)"]); rt, _ = bt(A["Trend on World (10m)"]); rbh, _ = bt(A["Buy & hold World"])
print("boot dual vs trend-on-World 1973-2026:", boot(rdm, rt), " vs buy&hold World:", boot(rdm, rbh))

# B. classic GEM with total-return ETFs
B = {
    "Buy & hold EFA": {"EFA": pd.Series(1.0, index=PX["EFA"].index)},
    "Buy & hold SPY": {"SPY": pd.Series(1.0, index=PX["SPY"].index)},
    "50/50 SPY + EFA (monthly rebalanced)": {"SPY": pd.Series(0.5, index=PX["SPY"].index), "EFA": pd.Series(0.5, index=PX["EFA"].index)},
    "GEM 12m (SPY vs EFA, T-bill filter)": dual("SPY", "EFA", 12),
    "Trend on 50/50": {"SPY": 0.5 * trend(PX["SPY"]), "EFA": 0.5 * trend(PX["EFA"])},
}
st = max(pd.DataFrame(w).dropna().index[0] for w in B.values())
B = {k: {a: s.loc[st:] for a, s in w.items()} for k, w in B.items()}
tB = report("B. Classic GEM, total-return ETFs", B, [("2002-09", "2012-12"), ("2013-01", "2026-12"), ("2002-09", "2026-12")])

# current readings
for a, b in (("SPX", "WORLD"), ("SPY", "EFA")):
    ra, rb = PX[a].iloc[-1] / PX[a].iloc[-13] - 1, PX[b].iloc[-1] / PX[b].iloc[-13] - 1
    print(f"Latest 12m ({PX[a].index[-1]:%Y-%m}): {a} {ra:+.1%}, {b} {rb:+.1%}, T-bills {tbill_12m().iloc[-1]:+.1%}")
tA.to_csv("dualmom_long.csv"); tB.to_csv("dualmom_gem.csv")
