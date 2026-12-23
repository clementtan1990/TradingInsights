"""One combined suite, 25% vs 10% steps, and the Main Street Meter as a core-size dial.

Combined-suite candidates (all x vol scaler, then rounded):
  v1        mean(trend, FCI, curve)
  v2        mean(trend, FCI, curve, real rate, NFCI)
  blend     average of the v1 and v2 exposures
  families  1/3 trend, 1/3 policy (mean of FCI and real rate), 1/3 markets (mean of curve and NFCI)
Sizing: exposure = core + (1 - core) x suite, with the core fixed (0/25/50%) or set by the MSM's
real-time percentile (fearful = bigger core)."""
from common import *

msm = main_street_meter(); pct = realtime_pct(msm)
V = VOTES

def raw(eq, kind):
    T, vs = lab.trend[eq], volscale(eq)
    F, C, R, N = V["FCI"], V["curve"], V["real rate"], V["NFCI"]
    v1 = (T + F + C) / 3; v2 = (T + F + C + R + N) / 5
    x = {"v1": v1, "v2": v2, "blend": (v1 + v2) / 2, "families": (T + (F + R) / 2 + (C + N) / 2) / 3}[kind]
    return x * vs

def rnd(x, step):
    return (x / step).round() * step

def msm_core(scheme):
    if scheme == "MSM 50/25/0":   # bottom 40% -> 50% core, middle -> 25%, top 20% -> 0%
        return pd.Series(np.select([pct < 0.4, pct < 0.8], [0.5, 0.25], 0.0), index=pct.index).where(pct.notna())
    if scheme == "MSM 75/50/25":
        return pd.Series(np.select([pct < 0.4, pct < 0.8], [0.75, 0.5], 0.25), index=pct.index).where(pct.notna())
    if scheme == "MSM linear":     # core = 50% x (1 - pct): 50% at the lowest reading, 0 at the highest
        return (0.5 * (1 - pct)).clip(0, 0.5)

rows = {}
for per, (eq, a, b) in PERIODS.items():
    base_m = lab._mask(eq, a, b, *V.values(), lab.trend[eq], volscale(eq), pct)
    rows[(per, "buy & hold")] = lab.stats(*lab.backtest(pd.Series(1.0, index=lab.ret[eq].index), eq), base_m)
    rows[(per, "live rule")] = lab.stats(*lab.backtest(V["FCI"] * lab.trend[eq], eq), base_m)
    for kind in ["v1", "v2", "blend", "families"]:
        for step in [0.10, 0.25]:
            rows[(per, f"{kind}, {int(step*100)}% steps")] = lab.stats(*lab.backtest(rnd(raw(eq, kind), step), eq), base_m)
    # sizing on the v2 suite with 25% steps
    s = rnd(raw(eq, "v2"), 0.25)
    for core in [0.25, 0.5]:
        rows[(per, f"v2 25%, fixed core {int(core*100)}%")] = lab.stats(*lab.backtest(rnd(core + (1 - core) * s, 0.25), eq), base_m)
    for scheme in ["MSM 50/25/0", "MSM 75/50/25", "MSM linear"]:
        c = msm_core(scheme)
        rows[(per, f"v2 25%, core by {scheme}")] = lab.stats(*lab.backtest(rnd(c + (1 - c) * s, 0.25), eq), base_m)
out = pd.DataFrame(rows).T
out["changes/yr"] = out["switches"] / out["months"] * 12
out.to_csv("combined_sizing.csv")

# current readings
T = lab.trend["NDX"]; vs = volscale("NDX")
now = {k: float(rnd(raw("NDX", k), st).dropna().iloc[-1]) for k in ["v1", "v2", "blend", "families"] for st in [0.25]}
c = msm_core("MSM 50/25/0").dropna().iloc[-1]
print("now (25% steps):", now, " MSM pct %.2f -> core %.0f%%" % (pct.dropna().iloc[-1], c * 100),
      " v2 with MSM core:", float(rnd(c + (1 - c) * rnd(raw("NDX", "v2"), 0.25), 0.25).dropna().iloc[-1]))
pd.set_option("display.width", 230)
print(out[["cagr", "vol", "sharpe", "maxdd", "exposure", "changes/yr"]].round(3).to_string())
