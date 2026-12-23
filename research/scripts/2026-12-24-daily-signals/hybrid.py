"""Hybrids: monthly suite v2, but the trend vote can switch OFF on any day (exit fast), and switches back
ON only at a month end (or daily with a band). Vol scaler and other votes as in the built monthly suite."""
from daily import *

def hybrid_trend(eq, band=0.0, reentry="month end"):
    p = px[eq]; per = p.index.to_period("M")
    mc = p.groupby(per).last(); ma_m = mc.rolling(10).mean()
    ma = pd.Series(ma_m.shift(1).reindex(per).values, index=p.index)   # last completed 10-month average
    Tm = (mc > ma_m).astype(float).where(ma_m.notna())
    month_vote = pd.Series(Tm.shift(1).reindex(per).values, index=p.index)  # vote set at last month end
    out, state, cur_m = [], np.nan, None
    for dt, price, mv, a in zip(p.index, p.values, month_vote.values, ma.values):
        m = dt.to_period("M")
        if m != cur_m:  # new month: take the month-end vote
            state, cur_m = mv, m
        if not np.isnan(a) and state == 1 and price < a * (1 - band):
            state = 0.0                                   # exit intramonth
        if reentry == "daily" and not np.isnan(a) and state == 0 and price > a * (1 + band):
            state = 1.0
        out.append(state)
    return pd.Series(out, index=p.index)

rows = {}
for per, (eq, a, b) in PER.items():
    Fm, Rm, Cm, Nm = (month_end(V[k], eq) for k in "FRCN")
    vs_m = (0.20 / (np.log(px[eq]).diff().groupby(px[eq].index.to_period("M")).std() * 252 ** .5)).clip(upper=1)
    p = px[eq]; per_ = p.index.to_period("M")
    to_d = lambda s: pd.Series(s.shift(1).reindex(per_).values, index=p.index)  # month-t values held in t+1
    Tm = trend_monthly(eq)
    s2m = thirds((Tm + (Fm + Rm) / 2 + (Cm + Nm) / 2) / 3 * vs_m)
    rows[(per, "monthly suite v2 (built)")] = run(eq, monthly_to_daily(s2m, eq), a=a, b=b)
    rows[(per, "monthly live rule (built)")] = run(eq, monthly_to_daily(Fm * Tm, eq), a=a, b=b)
    for band in [0.0, 0.02, 0.05]:
        for re in ["month end", "daily"]:
            T = hybrid_trend(eq, band, re)
            fam = (T + to_d((Fm + Rm) / 2) + to_d((Cm + Nm) / 2)) / 3
            rows[(per, f"suite v2, daily trend exit {band:.0%}, re-entry {re}")] = run(eq, thirds(fam * to_d(vs_m)), a=a, b=b)
            rows[(per, f"live rule, daily trend exit {band:.0%}, re-entry {re}")] = run(eq, to_d(Fm) * T, a=a, b=b)
out = pd.DataFrame(rows).T; out.to_csv("hybrid.csv")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(out[["cagr", "sharpe", "maxdd", "exposure", "trades_yr", "turnover_yr"]].round(3).to_string())
