"""Suite v1 and the live rule on the unseen 1972-86 period, now that the FCI reaches back to 1970."""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data, PERIODS

d = Data()
fci = pd.read_csv("fci_1970.csv", index_col=0, parse_dates=True).iloc[:, 0]
lab = Lab(d, fci=fci)
F = lab.fci_vote
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
rows = {}
for per, (eq, a, b) in PERIODS.items():
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    VS = (0.20 / rv).clip(upper=1.0)
    T = lab.trend[eq]
    suite = (((F + T + C) / 3) * VS / 0.1).round() * 0.1
    m = lab._mask(eq, a, b, F, T, C, VS)
    for name, sig in [("buy&hold", pd.Series(1.0, index=lab.ret[eq].index)), ("trend", T),
                      ("live: FCI AND trend", F * T), ("suite v1", suite), ("suite v1 + 50% core", 0.5 + 0.5 * suite)]:
        rows[(per, name)] = lab.stats(*lab.backtest(sig, eq), m)
out = pd.DataFrame(rows).T
out.to_csv("suite_by_period.csv")
print(out.round(3).to_string())
