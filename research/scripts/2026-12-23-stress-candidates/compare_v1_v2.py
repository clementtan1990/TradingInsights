"""Suite v1 vs suite v2 side by side: periods, crashes, calendar years, recent exposure.

Run after run.py in the same scratch directory (reuses its data cache)."""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data

d = Data()
fci = pd.read_csv(os.path.join(REPO, "research/scripts/2026-12-23-fci-methodology/fci_1970.csv"), index_col=0, parse_dates=True).iloc[:, 0]
lab = Lab(d, fci=fci); F = lab.fci_vote
def weekly_known(code, delay_days=5):
    s = d.daily(code).copy(); s.index = s.index + pd.Timedelta(days=delay_days); s = s[s.index < d.end]
    m = s.groupby(s.index.to_period("M")).last(); m.index = m.index.to_timestamp(); return m
RR = d.m("FEDFUNDS", how="mean") - d.m("CPILFESL", lag=1).pct_change(12, fill_method=None) * 100
NF = weekly_known("NFCI")
R = (RR < 2).astype(float).where(RR.notna()); N = (NF < 0).astype(float).where(NF.notna())
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
rnd = lambda x: (x / 0.1).round() * 0.1
def volscale(eq):
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    return (0.20 / rv).clip(upper=1.0)

def sigs(eq):
    T, V = lab.trend[eq], volscale(eq)
    return {"buy & hold": pd.Series(1.0, index=lab.ret[eq].index), "trend only": T, "live rule": F * T,
            "suite v1": rnd((F + T + C) / 3 * V), "suite v2": rnd((F + T + C + R + N) / 5 * V)}, (T, V)

out = {}
for per, (eq, a, b) in {"COMP 1972-86": ("COMP", "1972-01", "1986-12"), "NDX 1987-2004": ("NDX", "1987-01", "2004-12"),
                        "NDX 2005-26": ("NDX", "2005-01", "2026-12"), "NDX 1987-2026": ("NDX", "1987-01", "2026-12")}.items():
    S, (T, V) = sigs(eq); m = lab._mask(eq, a, b, F, T, C, V, R, N)
    for k, s in S.items():
        out[(per, k)] = lab.stats(*lab.backtest(s, eq), m)
tab = pd.DataFrame(out).T; tab.to_csv("compare_v1_v2.csv")

# crashes: return from peak month to trough month, NDX/COMP monthly
S_c, _ = sigs("COMP"); S_n, _ = sigs("NDX")
rows = []
for _, e in lab.episodes["COMP"].iterrows():
    pk, tr = e.peak.to_period("M").to_timestamp(), e.trough.to_period("M").to_timestamp()
    if pk < pd.Timestamp("1972-06-01"): continue
    eq, S = ("NDX", S_n) if pk >= pd.Timestamp("1987-01-01") else ("COMP", S_c)
    r = lab.ret[eq].loc[pk + pd.DateOffset(months=1): tr]; c = lab.cash.reindex(r.index)
    row = {"peak": f"{pk:%Y-%m}"}
    for k in ["buy & hold", "live rule", "suite v1", "suite v2"]:
        pos = S[k].shift(1).reindex(r.index)
        row[k] = (1 + pos * r + (1 - pos) * c).prod() - 1
    rows.append(row)
crash = pd.DataFrame(rows).set_index("peak"); crash.to_csv("compare_crashes.csv")

# calendar years, NDX 2015+
yrs = {}
for k, s in S_n.items():
    r, _ = lab.backtest(s, "NDX"); yrs[k] = (1 + r).groupby(r.index.year).prod() - 1
years = pd.DataFrame(yrs).loc[2015:]; years.to_csv("compare_years.csv")

T, V = sigs("NDX")[1]
recent = pd.DataFrame({"FCI": F, "trend": T, "curve": C, "real rate": R, "NFCI": N, "volscale": V,
                       "suite v1": S_n["suite v1"], "suite v2": S_n["suite v2"]}).loc["2025-06":]
recent.to_csv("compare_recent.csv")
pd.set_option("display.width", 220)
print(tab[["cagr", "vol", "sharpe", "maxdd", "exposure", "switches"]].round(3).to_string())
print((crash * 100).round(0).to_string()); print((years * 100).round(1).to_string()); print(recent.round(2).to_string())
