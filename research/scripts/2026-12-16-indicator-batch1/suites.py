"""Candidate suite configurations across all three test periods."""
import os, sys
REPO = os.environ.get("REPO", "."); sys.path.insert(0, REPO)
exec(open(os.path.join(REPO, "research/scripts/2026-12-16-indicator-batch1/run.py")).read().split("CANDIDATES = [")[0])
import numpy as np, pandas as pd
from research.lib.harness import PERIODS
curve = lab.vote_threshold(d.m("GS10") - d.m("TB3MS"), 0.0, on_below=False)
F = (fci < 6).astype(float).where(fci.notna())
VS = vol_target(lab, 0.20)
def suites(eq):
    T = lab.trend[eq]; vs = VS[eq]; one = pd.Series(1.0, index=T.index)
    s = {
        "buy & hold": one,
        "trend (10MMA)": T,
        "live: FCI AND trend": F * T,
        "mean(FCI, trend)": (F + T) / 2,
        "mean(trend, curve)": (T + curve) / 2,
        "trend x volscale": T * vs,
        "volscale only": vs,
        "mean(trend, curve) x volscale": (T + curve) / 2 * vs,
        "mean(FCI, trend, curve)": (F + T + curve) / 3,
        "mean(FCI, trend, curve) x volscale": (F + T + curve) / 3 * vs,
        "50% core + 50% mean(trend, curve) x volscale": 0.5 + 0.5 * (T + curve) / 2 * vs,
    }
    return s
rows = {}
for per, (eq, a, b) in PERIODS.items():
    S = suites(eq)
    need = [lab.trend[eq], curve, VS[eq]] + ([F] if eq == "NDX" else [])
    m = lab._mask(eq, a, b, *need)
    for k, sig in S.items():
        if "FCI" in k and eq == "COMP":
            continue
        rows[(per, k)] = lab.stats(*lab.backtest(sig, eq), m)
R = pd.DataFrame(rows).T
pd.set_option("display.width", 250)
print(R[["cagr", "vol", "sharpe", "maxdd", "exposure", "switches"]].round(3).to_string())
R.to_csv("suites.csv")
# current readings
last = lambda s: (s.dropna().index[-1].strftime("%Y-%m"), round(float(s.dropna().iloc[-1]), 2))
print("\ncurrent: trend", last(lab.trend["NDX"]), "FCI vote", last(F), "curve vote", last(curve), "10y-3m", last(d.m("GS10") - d.m("TB3MS")), "volscale", last(VS["NDX"]))
