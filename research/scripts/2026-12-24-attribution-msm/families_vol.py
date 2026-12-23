"""Suite v2 by family (1/3 steps): correlations between the three families, and with vs without the vol scaler."""
from common import *

F, C, R, N = VOTES["FCI"], VOTES["curve"], VOTES["real rate"], VOTES["NFCI"]
fam = pd.DataFrame({"price (trend)": lab.trend["COMP"], "policy (FCI, real rate)": (F + R) / 2,
                    "markets (curve, NFCI)": (C + N) / 2}).loc["1973":].dropna()
corr = fam.corr().round(2)
# NDX era too
famn = pd.DataFrame({"price (trend)": lab.trend["NDX"], "policy (FCI, real rate)": (F + R) / 2,
                     "markets (curve, NFCI)": (C + N) / 2}).loc["1987":].dropna()
corr_n = famn.corr().round(2)
within = pd.Series({"FCI vs real rate": F.corr(R), "curve vs NFCI": C.corr(N)}).round(2)
# how often the families point the same way (score >= 0.5 = leaning on)
lean = (fam >= 0.5)
agree = pd.Series({f"{a} & {b}": (lean[a] == lean[b]).mean() for i, a in enumerate(lean) for b in list(lean)[i + 1:]}).round(2)

rnd = lambda x, st: (x / st).round() * st
rows = {}
for per, (eq, a, b) in PERIODS.items():
    T, vs = lab.trend[eq], volscale(eq)
    fsc = (T + (F + R) / 2 + (C + N) / 2) / 3
    m = lab._mask(eq, a, b, F, C, R, N, T, vs)
    for k, sig in [("families 1/3, with vol scaler", rnd(fsc * vs, 1 / 3)),
                   ("families 1/3, no vol scaler", rnd(fsc, 1 / 3)),
                   ("suite v1 10%, with vol scaler", rnd((T + F + C) / 3 * vs, 0.1)),
                   ("suite v1 10%, no vol scaler", rnd((T + F + C) / 3, 0.1))]:
        rows[(per, k)] = lab.stats(*lab.backtest(sig, eq), m)
    r1, _ = lab.backtest(rnd(fsc * vs, 1 / 3), eq); r0, _ = lab.backtest(rnd(fsc, 1 / 3), eq)
    rows[(per, "families 1/3, with vol scaler")]["P(vol helps)"] = lab._sharpe_diff_boot(r1, r0, m)["p_better"]
out = pd.DataFrame(rows).T
out["changes/yr"] = out["switches"] / out["months"] * 12
# how often the vol scaler changes the rounded family exposure, NDX 1987+
T, vs = lab.trend["NDX"], volscale("NDX"); fsc = (T + (F + R) / 2 + (C + N) / 2) / 3
w, wo = rnd(fsc * vs, 1 / 3).loc["1987":], rnd(fsc, 1 / 3).loc["1987":]
changed = (w != wo)[w.notna() & wo.notna()]
corr.to_csv("family_corr_comp1973.csv"); corr_n.to_csv("family_corr_ndx1987.csv"); out.to_csv("families_vol.csv")
pd.set_option("display.width", 220)
print(corr.to_string()); print(corr_n.to_string()); print(within.to_string()); print(agree.to_string())
print(out[["cagr", "vol", "sharpe", "maxdd", "exposure", "changes/yr", "P(vol helps)"]].round(3).to_string())
print("vol scaler changes the rounded exposure in %.0f%% of months (NDX 1987+); months:" % (100 * changed.mean()),
      ", ".join(sorted({f"{d:%Y}" for d in changed[changed].index})))
print("now: with vol %.2f, without %.2f" % (rnd(fsc * vs, 1 / 3).dropna().iloc[-1], rnd(fsc, 1 / 3).dropna().iloc[-1]))
