"""Batch 1 of candidate votes through the standard harness.

Run from any scratch directory:
    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-16-indicator-batch1/run.py
Writes scorecard.csv and details.txt to the current directory.
"""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data
from insights.config import MAPPING, START_DATE
from insights.data import build_monthly_panel, fetch_series
from insights.signals import build_paulsen_fci

d = Data()
# FCI from the production pipeline (keyless FRED download, release-lagged)
series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, d.end)
_, _, _, fci = build_paulsen_fci(raw)
lab = Lab(d, fci=fci)

def momentum(L, n):
    return {k: (px > px.shift(n)).astype(float).where(px.shift(n).notna()) for k, px in L.px.items()}

def vol_target(L, target):
    out = {}
    for k, code in (("NDX", "NASDAQ100"), ("COMP", "NASDAQCOM")):
        dd = L.d.daily(code); dd = dd[dd.index < L.d.end]
        lr = np.log(dd).diff()
        rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252)  # realised vol within the month
        rv.index = rv.index.to_timestamp()
        out[k] = (target / rv).clip(upper=1.0)
    return out

CANDIDATES = [
    # name, vote fn, grid, default, source
    ("Time-series momentum (price > n months ago)", momentum, [6, 9, 12], 12, "Moskowitz, Ooi & Pedersen (2012)"),
    ("Volatility targeting (target / 1m realised vol)", vol_target, [0.15, 0.20, 0.25], 0.20, "Moreira & Muir (2017)"),
    ("Unemployment trend (UNRATE <= n-m avg, lag 1)", lambda L, n: L.vote_below_ma(L.d.m("UNRATE", lag=1), n), [6, 12, 18], 12, "growth-trend timing; Sahm (2019)"),
    ("Initial claims trend (claims <= n-m avg, lag 1)", lambda L, n: L.vote_below_ma(L.d.m("ICSA", how="mean", lag=1), n), [6, 12, 18], 12, "claims as leading indicator (Conference Board LEI)"),
    ("Sahm rule real-time (< threshold, lag 1)", lambda L, th: L.vote_threshold(L.d.m("SAHMREALTIME", lag=1), th), [0.3, 0.5, 0.7], 0.5, "Sahm (2019)"),
    ("Yield curve 10y-3m (> threshold)", lambda L, th: L.vote_threshold(L.d.m("GS10") - L.d.m("TB3MS"), th, on_below=False), [-0.5, 0.0, 0.5], 0.0, "Estrella & Mishkin (1998)"),
    ("Credit Baa-10y (<= n-m avg, monthly avg)", lambda L, n: L.vote_below_ma(L.d.m("BAA") - L.d.m("GS10"), n), [9, 12, 18], 12, "Gilchrist & Zakrajsek (2012) [proxy]"),
    ("Paulsen FCI (< threshold)", lambda L, th: (fci < th).astype(float).where(fci.notna()), [5, 6, 7], 6, "Paulsen"),
]

rows, details = [], []
for name, fn, grid, default, src in CANDIDATES:
    print("evaluating", name, flush=True)
    res = lab.evaluate(name, fn, grid, default)
    row = res.row(); row["source"] = src
    rows.append(row); details.append(res.summary())
sc = pd.DataFrame(rows).set_index("candidate")
sc.to_csv("scorecard.csv")
open("details.txt", "w").write("\n\n".join(details))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(sc.drop(columns=["source"]).round(2).to_string())
