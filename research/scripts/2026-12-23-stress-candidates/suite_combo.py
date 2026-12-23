"""Suite v1 with the real policy rate level and/or the NFCI level added: by period, threshold grid, bootstrap.

Run after run.py in the same scratch directory (reuses its data cache)."""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data, PERIODS
import importlib.util
spec = importlib.util.spec_from_file_location("b3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.py"))
d = Data()
fci = pd.read_csv(os.path.join(REPO, "research/scripts/2026-12-23-fci-methodology/fci_1970.csv"), index_col=0, parse_dates=True).iloc[:, 0]
lab = Lab(d, fci=fci); F = lab.fci_vote

def weekly_known(code, delay_days=5):
    s = d.daily(code).copy(); s.index = s.index + pd.Timedelta(days=delay_days); s = s[s.index < d.end]
    m = s.groupby(s.index.to_period("M")).last(); m.index = m.index.to_timestamp(); return m
RR = d.m("FEDFUNDS", how="mean") - d.m("CPILFESL", lag=1).pct_change(12, fill_method=None) * 100
NF = weekly_known("NFCI")
_e = pd.read_csv(d.cache / "ebp.csv", parse_dates=["date"]).set_index("date")["ebp"]
_e.index = _e.index.to_period("M").to_timestamp(); EB = _e[_e.index < d.end].shift(1)  # run.py downloads ebp.csv
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
rnd = lambda x: (x / 0.1).round() * 0.1

def vs(eq):
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    return (0.20 / rv).clip(upper=1.0)

def variants(rr_th=2.0, nf_th=0.0, eb_th=0.25):
    R = (RR < rr_th).astype(float).where(RR.notna()); N = (NF < nf_th).astype(float).where(NF.notna())
    E = (EB < eb_th).astype(float).where(EB.notna())
    return {"suite v1": lambda T, V: rnd((F + T + C) / 3 * V),
            "+ real rate": lambda T, V: rnd((F + T + C + R) / 4 * V),
            "+ NFCI": lambda T, V: rnd((F + T + C + N) / 4 * V),
            "+ both": lambda T, V: rnd((F + T + C + R + N) / 5 * V),
            "+ real rate + EBP": lambda T, V: rnd((F + T + C + R + E) / 5 * V),
            "+ all three": lambda T, V: rnd((F + T + C + R + N + E) / 6 * V)}, (R, N, E)

rows = {}; boots = {}
vv, (R, N, E) = variants()
for per, (eq, a, b) in PERIODS.items():
    T, V = lab.trend[eq], vs(eq); m = lab._mask(eq, a, b, F, T, C, V, R, N, E)
    for k, f in vv.items():
        rows[(per, k)] = lab.stats(*lab.backtest(f(T, V), eq), m)
out = pd.DataFrame(rows).T
# pooled bootstrap on NDX 1987-2026 and COMP 1972-86 combined is not one series; report both
for eq, a, b in [("COMP", "1972-01", "1986-12"), ("NDX", "1987-01", "2026-12"), ("COMP", "1972-01", "2026-12")]:
    T, V = lab.trend[eq], vs(eq); m = lab._mask(eq, a, b, F, T, C, V, R, N, E)
    base, _ = lab.backtest(vv["suite v1"](T, V), eq)
    for k in ["+ real rate", "+ NFCI", "+ both", "+ real rate + EBP", "+ all three"]:
        r, _ = lab.backtest(vv[k](T, V), eq)
        boots[(f"{eq} {a[:4]}-{b[:4]}", k)] = lab._sharpe_diff_boot(r, base, m)["p_better"]
# threshold neighbourhood: dSharpe vs suite v1 by period
grid = []
for rr_th in [1.0, 2.0, 3.0]:
    for nf_th in [-0.25, 0.0, 0.25]:
        vg, (Rg, Ng, Eg) = variants(rr_th, nf_th); r = dict(rr_th=rr_th, nf_th=nf_th)
        for per, (eq, a, b) in PERIODS.items():
            T, V = lab.trend[eq], vs(eq); m = lab._mask(eq, a, b, F, T, C, V, Rg, Ng, Eg)
            s0 = lab.stats(*lab.backtest(vg["suite v1"](T, V), eq), m)["sharpe"]
            r[per[:9]] = lab.stats(*lab.backtest(vg["+ both"](T, V), eq), m)["sharpe"] - s0
        grid.append(r)
grid = pd.DataFrame(grid)
out.to_csv("suite_combo.csv"); grid.to_csv("suite_combo_grid.csv"); pd.Series(boots).to_csv("suite_combo_boot.csv")
pd.set_option("display.width", 200)
print(out[["cagr", "sharpe", "maxdd", "exposure", "switches"]].round(3).to_string())
print(pd.Series(boots).round(2).to_string()); print(grid.round(3).to_string(index=False))
print("current: RR %.2f NFCI %.3f" % (RR.dropna().iloc[-1], NF.dropna().iloc[-1]))
