"""Robustness of the step-size result and of MSM-based core sizing."""
import importlib.util, os
from common import *
spec = importlib.util.spec_from_file_location("cs", os.path.join(os.path.dirname(os.path.abspath(__file__)), "combined_sizing.py"))
import types
src = open(spec.origin).read().split("rows = {}")[0]  # reuse definitions only
ns = {}; exec(src, ns)
raw, rnd, msm_core, pct = ns["raw"], ns["rnd"], ns["msm_core"], ns["pct"]

rows = []
for kind in ["v1", "v2", "families"]:
    for step in [0.10, 0.20, 0.25, 1 / 3, 0.50]:
        r = {"suite": kind, "step": round(step, 2)}
        for per, (eq, a, b) in PERIODS.items():
            m = lab._mask(eq, a, b, *VOTES.values(), lab.trend[eq], volscale(eq), pct)
            st = lab.stats(*lab.backtest(rnd(raw(eq, kind), step), eq), m)
            r[per[:9]] = f"{st['sharpe']:.2f} / {st['maxdd']:.0%}"
        rows.append(r)
steps = pd.DataFrame(rows); steps.to_csv("step_grid.csv", index=False)

# MSM core vs a fixed core with the same average size, families suite at 25% steps
brow = []
for per, (eq, a, b) in PERIODS.items():
    m = lab._mask(eq, a, b, *VOTES.values(), lab.trend[eq], volscale(eq), pct)
    s = rnd(raw(eq, "families"), 0.25)
    c = msm_core("MSM 50/25/0"); avg = float(c[m.reindex(c.index, fill_value=False)].mean())
    r_m, p_m = lab.backtest(rnd(c + (1 - c) * s, 0.25), eq)
    r_f, p_f = lab.backtest(rnd(avg + (1 - avg) * s, 0.25), eq)
    sm, sf = lab.stats(r_m, p_m, m), lab.stats(r_f, p_f, m)
    s0 = lab.stats(*lab.backtest(s, eq), m)
    brow.append(dict(period=per, avg_core=avg, no_core=f"{s0['cagr']:.1%} {s0['sharpe']:.2f} {s0['maxdd']:.0%}",
                     fixed_core=f"{sf['cagr']:.1%} {sf['sharpe']:.2f} {sf['maxdd']:.0%}",
                     msm_core=f"{sm['cagr']:.1%} {sm['sharpe']:.2f} {sm['maxdd']:.0%}",
                     p_msm_better=lab._sharpe_diff_boot(r_m, r_f, m)["p_better"]))
core = pd.DataFrame(brow); core.to_csv("msm_core_vs_fixed.csv", index=False)
# where the MSM core sat over time
c = msm_core("MSM 50/25/0")
byd = c.groupby((c.index.year // 5) * 5).mean()
pd.set_option("display.width", 220)
print(steps.to_string(index=False)); print(core.to_string(index=False)); print((byd * 100).round(0).to_string())
