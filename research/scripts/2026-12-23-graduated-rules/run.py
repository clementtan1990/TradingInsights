"""Graduated trend + FCI rules, with an FCI look-back window.

Rule A: 100% when trend on; 50% when trend off and the FCI signal on; 0% when both off.
Rule B: 100% unless both off (then 0%).
FCI signal off when the 3m FCI was >= 6 at any point in the last L months (L = 1 is the current reading).

    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-23-graduated-rules/run.py
"""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data, PERIODS

d = Data()
fci = pd.read_csv(os.path.join(REPO, "research/scripts/2026-12-23-fci-methodology/fci_1970.csv"),
                  index_col=0, parse_dates=True).iloc[:, 0]
lab = Lab(d, fci=fci)
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
LOOKBACKS = [1, 6, 12, 18]

def fci_vote(L):
    hit = (fci >= 6).astype(float).where(fci.notna())
    return 1 - hit.rolling(L, min_periods=L).max()

def vs(eq):
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    return rv

# ---- 1. Paulsen's claim: is volatility higher after the FCI reaches 6?
vrows = []
rv = vs("COMP"); fwd = {h: rv[::-1].rolling(h).mean()[::-1].shift(-1) for h in (3, 6, 12)}  # mean vol over next h months
fwd_dd = lab.fwd_dd["COMP"]
for L in LOOKBACKS:
    F = fci_vote(L); m = F.notna() & (F.index >= "1972-01-01")
    for state, mask in [("FCI signal off", m & (F == 0)), ("FCI signal on", m & (F == 1))]:
        vrows.append(dict(lookback=L, state=state, share=mask.sum() / m.sum(),
                          **{f"vol next {h}m": fwd[h][mask].mean() for h in (3, 6, 12)},
                          **{"P(20% fall in 12m)": (fwd_dd[mask] <= -0.2).mean()}))
vol = pd.DataFrame(vrows); vol.to_csv("fci_vs_future_vol.csv")

# ---- 2. rules by period
rows, boots = {}, {}
for per, (eq, a, b) in PERIODS.items():
    T = lab.trend[eq]
    V = (0.20 / vs(eq)).clip(upper=1.0)
    base = {"buy & hold": pd.Series(1.0, index=lab.ret[eq].index), "trend only": T,
            "live: FCI AND trend": lab.fci_vote * T,
            "suite v1": (((lab.fci_vote + T + C) / 3 * V) / 0.1).round() * 0.1}
    m = lab._mask(eq, a, b, fci_vote(18), T, V)
    for k, sig in base.items():
        rows[(per, k)] = lab.stats(*lab.backtest(sig, eq), m)
    rt, _ = lab.backtest(T, eq)
    for L in LOOKBACKS:
        F = fci_vote(L)
        for k, sig in [(f"A: 50/50 steps, lookback {L}m", 0.5 * T + 0.5 * F.clip(lower=T)),
                       (f"B: out only if both off, lookback {L}m", ((T + F) > 0).astype(float).where(T.notna() & F.notna()))]:
            r, _ = lab.backtest(sig, eq)
            rows[(per, k)] = lab.stats(r, _, m)
            boots[(per, k)] = lab._sharpe_diff_boot(r, rt, m)["p_better"]
out = pd.DataFrame(rows).T
out["P(beats trend)"] = pd.Series(boots)
out.to_csv("rules_by_period.csv")

pd.set_option("display.width", 220)
print(vol.round(3).to_string(index=False))
print(out[["cagr", "vol", "sharpe", "maxdd", "exposure", "switches", "P(beats trend)"]].round(3).to_string())
