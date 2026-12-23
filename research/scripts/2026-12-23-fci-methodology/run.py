"""FCI rebuilt to Paulsen's Sep-2026 method (from 1970) through the standard harness.

    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-23-fci-methodology/run.py
Writes details.txt and scorecard.csv to the current directory.
"""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import pandas as pd
from research.lib.harness import Lab, Data
from insights.config import MAPPING
from insights.data import build_monthly_panel
from insights.signals import build_paulsen_fci

d = Data()
series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, d.end)
_, flags, _, fci = build_paulsen_fci(raw)
fci.to_csv("fci_1970.csv")
lab = Lab(d, fci=fci)
res = lab.evaluate("Paulsen FCI, 1970 method (< threshold)", lambda L, th: (fci < th).astype(float).where(fci.notna()), [5, 6, 7], 6)
open("details.txt", "w").write(res.summary())
pd.DataFrame([res.row()]).set_index("candidate").to_csv("scorecard.csv")
print(res.summary())
