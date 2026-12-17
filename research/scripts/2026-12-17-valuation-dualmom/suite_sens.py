"""Sensitivity: valuation votes as a 4th vote in QQQ suite v1 (NDX), and on ACWI (VWRA)."""
import warnings; warnings.filterwarnings("ignore")
from common import *
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "valuation.py")).read().split("# ---- 0.")[0].split("from common import *")[1])
from insights.config import MAPPING
from insights.data import build_monthly_panel
from insights.signals import build_paulsen_fci
series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, END); _, _, _, fci = build_paulsen_fci(raw)
F = (fci < 6).astype(float).where(fci.notna()); T = trend(PX["NDX"]); Cv = (GS10 - TB3 > 0).astype(float)
VS = (0.20 / vol_month(d.daily("NASDAQ100"))).clip(upper=1.0)
r10 = lambda x: (np.round(x * 10) / 10).clip(0, 1)
base = r10((F + T + Cv) / 3 * VS)
rows = []
cands = {f"Trio grid {k}": VOTES["Trio (2 of 3 on)"][0](k) for k in (0.8, 1.0, 1.2)}
cands.update({f"Household gap < {h}": VOTES["Household equity share"][0](h) for h in (10, 15, 20)})
cands.update({f"Real price dev < {p}": VOTES["Real price vs trend"][0](p) for p in (0.2, 0.3, 0.4)})
for nm, v in cands.items():
    s = r10((F + T + Cv + v) / 4 * VS)
    common = pd.concat([s, base], axis=1).dropna().index
    rs, ps = bt({"NDX": s.loc[common[0]:]}); rb, pb = bt({"NDX": base.loc[common[0]:]})
    row = {"4th vote": nm}
    for a, b in (("1988-01", "2004-12"), ("2005-01", "2026-12"), ("1988-01", "2026-12")):
        x, y = stats(rs, ps, a, b), stats(rb, pb, a, b)
        row[f"dSharpe {a[:4]}-{b[2:4]}"] = round(x["sharpe"] - y["sharpe"], 3)
        if a == "1988-01" and b == "2026-12":
            row["maxDD (base)"] = f"{x['maxdd']:.0%} ({y['maxdd']:.0%})"; row["CAGR (base)"] = f"{x['cagr']:.1%} ({y['cagr']:.1%})"
    row["boot P"] = boot(rs, rb)["p_better"]
    rows.append(row)
t = pd.DataFrame(rows).set_index("4th vote"); pd.set_option("display.width", 250); print(t.to_string()); t.to_csv("suite_4th_vote_sensitivity.csv")
