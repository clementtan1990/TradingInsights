"""Q3: Paulsen's Main Street Meter (consumer confidence / unemployment) as an overlay.

1) Rebuild the MSM and check it against his chart and current reading (about 12, 25th percentile).
2) Reproduce his quintile table (S&P 500 total return, forward 1y and 3y) with full-sample quintiles,
   then with real-time quintiles (only history known at the time).
3) Standard harness: vote off when the MSM is in its real-time top quintile; then add it to suite v2."""
from common import *
from research.lib.harness import Result

msm = main_street_meter()
msm.to_csv("main_street_meter.csv")
pct_rt = realtime_pct(msm)
print("MSM latest %.1f (%s), real-time pct %.2f, full-sample pct %.2f, mean since 1955 %.1f" % (
    msm.dropna().iloc[-1], msm.dropna().index[-1].strftime("%Y-%m"), pct_rt.dropna().iloc[-1],
    (msm.dropna() <= msm.dropna().iloc[-1]).mean(), msm["1955":].mean()))
for y in ["1969", "1982", "2000", "2009", "2020"]:
    s = msm[y]; print(f"  {y}: max {s.max():.1f} min {s.min():.1f}")

# S&P 500 total return index (Shiller monthly), forward returns
sh = pd.read_csv(d.cache / "shiller.csv", parse_dates=["Date"]).set_index("Date")
p, dv = sh["SP500"], sh["Dividend"]
tr = (p + dv / 12).div(p.shift(1)).fillna(1).cumprod()
tr.index = tr.index.to_period("M").to_timestamp()
f1 = tr.shift(-12) / tr - 1
f3 = (tr.shift(-36) / tr) ** (1 / 3) - 1
rows = []
for kind, q in [("full-sample", msm.loc["1955":].rank(pct=True)), ("real-time", pct_rt)]:
    qq = pd.cut(q, [0, .2, .4, .6, .8, 1.0], labels=["Q1 low", "Q2", "Q3", "Q4", "Q5 high"], include_lowest=True)
    for lab_ in qq.cat.categories:
        mk = (qq == lab_).reindex(f1.index, fill_value=False)
        rows.append(dict(quintiles=kind, bucket=lab_, months=int(mk.sum()), fwd_1y=f1[mk].mean(), fwd_3y=f3[mk].mean()))
quint = pd.DataFrame(rows); quint.to_csv("msm_quintiles.csv", index=False)
print(quint.round(3).to_string(index=False))

# harness: vote = 1 unless MSM in real-time top quintile (grid on the cut-off)
vote = lambda L, th: (pct_rt < th).astype(float).where(pct_rt.notna())
res = lab.evaluate("Main Street Meter (off when real-time pct >= th)", vote, [0.7, 0.8, 0.9], 0.8)
trend_var = lambda L, n: L.vote_above_ma(msm, n)  # confidence improving = on
res2 = lab.evaluate("Main Street Meter trend (on when above n-m avg)", trend_var, [6, 12, 18], 12)
open("msm_harness.txt", "w").write(res.summary() + "\n\n" + res2.summary())
print(res.summary()); print(res2.row())

# suite v2 + MSM
ALL = ["FCI", "curve", "real rate", "NFCI"]
M = vote(None, 0.8)
srows = {}
for per, (eq, a, b) in PERIODS.items():
    m = lab._mask(eq, a, b, *VOTES.values(), lab.trend[eq], volscale(eq), M)
    for k, s in [("suite v2", suite(eq, ALL)), ("suite v2 + MSM", suite(eq, ALL + ["MSM"], extra={"MSM": M}))]:
        srows[(per, k)] = lab.stats(*lab.backtest(s, eq), m)
su = pd.DataFrame(srows).T; su.to_csv("suite_v2_msm.csv")
print(su[["cagr", "sharpe", "maxdd", "exposure"]].round(3).to_string())
print("MSM vote now:", M.dropna().iloc[-1])
