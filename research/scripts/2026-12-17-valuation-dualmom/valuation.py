"""Valuation ('quantamental') votes, incl. Paulsen's 'Troubling Trio', tested real-time.

Paulsen's charts fit each trendline on the whole 1948-2026 history, which uses future data.
Here every trend, average and percentile is fitted only on data available at each month
(expanding window from 1952, 20 years minimum), so votes start in 1972.

Votes (1 = not stretched / stay invested):
  real price vs trend      dev_px  < th   (grid 20/30/40%)
  real EPS vs trend        dev_eps < th   (grid 20/30/40%), EPS lagged 6 months
  household equity share   hh_gap  < th   (grid 10/15/20 points above its real-time average)
  CAPE percentile          pct     < q    (grid 0.7/0.8/0.9)
  Trio                     at least 2 of the 3 Paulsen votes on
"""
from common import *

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
VOTES = {
    "Real price vs trend": (lambda th: (DEV_PX < th).astype(float).where(DEV_PX.notna()), [0.2, 0.3, 0.4], 0.3),
    "Real EPS vs trend": (lambda th: (DEV_EPS < th).astype(float).where(DEV_EPS.notna()), [0.2, 0.3, 0.4], 0.3),
    "Household equity share": (lambda th: (HH_GAP < th).astype(float).where(HH_GAP.notna()), [10, 15, 20], 15),
    "CAPE percentile": (lambda q: (CAPE_PCT < q).astype(float).where(CAPE_PCT.notna()), [0.7, 0.8, 0.9], 0.8),
}
def trio(p=0.3, e=0.3, h=15):
    vs = [VOTES["Real price vs trend"][0](p), VOTES["Real EPS vs trend"][0](e), VOTES["Household equity share"][0](h)]
    s = sum(vs); return (s >= 2).astype(float).where(pd.concat(vs, axis=1).notna().all(axis=1))
VOTES["Trio (2 of 3 on)"] = (lambda k: trio(*{0.8: (0.2, 0.2, 10), 1.0: (0.3, 0.3, 15), 1.2: (0.4, 0.4, 20)}[k]), [0.8, 1.0, 1.2], 1.0)

# ---- 0. current readings
last = lambda s: (s.dropna().index[-1].strftime("%Y-%m"), round(float(s.dropna().iloc[-1]), 3))
print("== Latest readings (month, value) ==")
for nm, s in [("real price vs trend", DEV_PX), ("real EPS vs trend (lag 6)", DEV_EPS), ("household equity %", HH),
              ("household gap vs real-time avg (pts)", HH_GAP), ("CAPE (own calc)", CAPE), ("CAPE percentile", CAPE_PCT)]:
    print(f"  {nm:40s} {last(s)}")
print("  full-sample (hindsight) fit of real price, for comparison with Paulsen's 38.6%:",
      round(float(np.exp(np.log(REAL_PX.loc['1952':]).values[-1] - np.polyval(np.polyfit(np.arange(len(REAL_PX.loc['1952':])), np.log(REAL_PX.loc['1952':]).values, 1), len(REAL_PX.loc['1952':]) - 1)) - 1), 3))

# ---- 1. what do they predict? S&P 500, 1972+
px = PX["SPX"]
fwd = {h: px.shift(-h) / px - 1 for h in (12, 36, 60)}
fall = (fwd_dd(px) <= -0.2).astype(float).where(fwd_dd(px).notna())
rows = []
for nm, s in [("Real price vs trend", DEV_PX), ("Real EPS vs trend", DEV_EPS), ("Household gap", HH_GAP), ("CAPE pct", CAPE_PCT)]:
    s = s.reindex(px.index)
    row = {"feature": nm}
    for h, f in fwd.items():
        m = s.notna() & f.notna() & (s.index >= "1972-01-01")
        row[f"rank corr fwd {h}m"] = round(s[m].rank().corr(f[m].rank()), 2)
    m = s.notna() & fall.notna() & (s.index >= "1972-01-01")
    row["AUC 20% fall 12m"] = round(auc(s[m], fall[m]), 2)
    rows.append(row)
pred = pd.DataFrame(rows).set_index("feature"); print("\n== Predictive content on S&P 500 since 1972 (negative corr = high valuation, low future return) =="); print(pred.to_string())

# ---- 2. as votes, by period
PER = [("SPX", "1972-01", "1986-12"), ("SPX", "1987-01", "2004-12"), ("SPX", "2005-01", "2026-12"),
       ("NDX", "1987-01", "2026-12"), ("ACWI", "1988-01", "2026-12")]
rows, details = [], {}
for nm, (fn, grid, dflt) in VOTES.items():
    v = fn(dflt)
    row = {"vote": nm, "time off 1972+": round(1 - v.loc["1972":].mean(), 2), "off now": int(v.dropna().iloc[-1] == 0)}
    for eq, a, b in PER:
        T = trend(PX[eq])
        common = pd.concat([T, v, RET[eq]], axis=1).dropna().index
        sigs = {"trend": T, "mean": (T + v) / 2, "and": T * v, "bh": pd.Series(1.0, index=T.index)}
        res = {k: stats(*bt({eq: s.loc[common[0]:]}), a, b) for k, s in sigs.items()}
        details[(nm, f"{eq} {a[:4]}-{b[:4]}")] = res
        row[f"dSh mean {eq} {a[:4]}-{b[2:4]}"] = round(res["mean"]["sharpe"] - res["trend"]["sharpe"], 2)
    # plateau: pooled mean improvement over the 3 SPX periods for each grid value
    pl = []
    for g in grid:
        vg = fn(g); ds = []
        for eq, a, b in PER[:3]:
            T = trend(PX[eq]); common = pd.concat([T, vg], axis=1).dropna().index
            ds.append(stats(*bt({eq: ((T + vg) / 2).loc[common[0]:]}), a, b)["sharpe"] - stats(*bt({eq: T.loc[common[0]:]}), a, b)["sharpe"])
        pl.append(np.mean(ds))
    row["plateau (grid improves)"] = f"{sum(x > 0 for x in pl)}/3"
    T = trend(PX["SPX"]); common = pd.concat([T, v], axis=1).dropna().index
    row["boot P(mean>trend) SPX 72-26"] = boot(bt({"SPX": ((T + v) / 2).loc[common[0]:]})[0].loc["1972":], bt({"SPX": T.loc[common[0]:]})[0].loc["1972":])["p_better"]
    rows.append(row)
tab = pd.DataFrame(rows).set_index("vote")
print("\n== Votes: Sharpe change of mean(trend, vote) vs trend alone, by period =="); print(tab.T.to_string())

print("\n== Detail: Sharpe / max DD / exposure ==")
for (nm, per), res in details.items():
    print(f"{nm:24s} {per:15s} " + "  ".join(f"{k}: {r['sharpe']:.2f}/{r['maxdd']:.0%}/{r['exposure']:.0%}" for k, r in res.items()))

# ---- 3. added to QQQ suite v1 (NDX) and as a core-floor sizing rule
from insights.config import MAPPING
from insights.data import build_monthly_panel
from insights.signals import build_paulsen_fci
series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, END); _, _, _, fci = build_paulsen_fci(raw)
F = (fci < 6).astype(float).where(fci.notna()); T = trend(PX["NDX"]); Cv = (GS10 - TB3 > 0).astype(float)
nd = yahoo("^NDX", "NDX_daily") if False else None
VS = (0.20 / vol_month(d.daily("NASDAQ100"))).clip(upper=1.0)
V = VOTES["Trio (2 of 3 on)"][0](1.0)
round10 = lambda x: (np.round(x * 10) / 10).clip(0, 1)
rules = {"trend": T, "live FCI AND trend": F * T, "suite v1": round10((F + T + Cv) / 3 * VS),
         "suite v1 + trio": round10((F + T + Cv + V) / 4 * VS),
         "trend, 50% core only when trio on": T.where(T == 1, 0.5 * V)}
common = pd.concat(list(rules.values()), axis=1).dropna().index
out = {}
for a, b in (("1988-01", "2004-12"), ("2005-01", "2026-12"), ("1988-01", "2026-12")):
    for k, s in rules.items():
        out[(f"{a[:4]}-{b[:4]}", k)] = stats(*bt({"NDX": s.loc[common[0]:]}), a, b)
print("\n== NDX: suite v1 with the trio as a 4th vote =="); print(pd.DataFrame(out).T.round(3).to_string())
r4 = bt({"NDX": rules["suite v1 + trio"].loc[common[0]:]})[0]; r3 = bt({"NDX": rules["suite v1"].loc[common[0]:]})[0]
print("boot suite+trio vs suite v1:", boot(r4, r3))
tab.to_csv("valuation_votes.csv"); pred.to_csv("valuation_predictive.csv")
