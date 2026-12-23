"""Daily-refreshed signals vs the monthly suite.

Each input enters on the day it is (approximately) published:
  yields, T-bill, fed funds: daily, same day      NFCI: Friday reading, the following Wednesday (+5 days)
  oil (monthly avg): ~5th of next month           wages: ~7th (jobs report)
  Treasury deficit: ~12th                         CPI / core CPI: ~13th        real M2: ~26th
Release days are typical calendar days, not exact ALFRED dates.
FCI(day) = mean(count at end of month t-2, count at end of t-1, latest count): a 3-month average whose
current month updates as data arrive. At each month end it equals the monthly FCI.
Signals computed after the close of day D are traded at the close of D+1 (held from D+2).

    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-24-daily-signals/daily.py
"""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Data

d = Data()
END = d.end
RELEASE_DAY = {"oil": 5, "wage": 7, "wage_all": 7, "deficit": 12, "cpi": 13, "core": 13, "m2": 26}

def dly(code):
    s = d.daily(code); return s[s.index < END]

px = {"NDX": dly("NASDAQ100"), "COMP": dly("NASDAQCOM")}
days = px["NDX"].index.union(px["COMP"].index)
def on_days(s):  # forward-fill a dated series onto trading days
    return s.sort_index().reindex(s.index.union(days)).ffill().reindex(days)

def monthly(code):
    s = d.daily(code); s.index = s.index.to_period("M").to_timestamp(); return s.groupby(level=0).last()

def released(flag_m, key):
    """Monthly series dated by observation month -> dated by its release day in the next month."""
    s = flag_m.dropna().copy()
    s.index = s.index + pd.offsets.MonthBegin(1) + pd.Timedelta(days=RELEASE_DAY[key] - 1)
    return on_days(s)

# ---- FCI components, each as a daily 0/1 flag (1 = restrictive)
y10, y2 = on_days(dly("DGS10")), on_days(dly("DGS2"))
lag1y = lambda s: s.shift(252)
flags = pd.DataFrame(index=days)
flags["10y"] = (y10 > lag1y(y10)).astype(float).where(lag1y(y10).notna())
flags["2y"] = (y2 > lag1y(y2)).astype(float).where(lag1y(y2).notna())
cv = y10 - y2
flags["curve"] = (cv < lag1y(cv)).astype(float).where(lag1y(cv).notna())
ttm = monthly("MTSDS133FMS").rolling(12).sum()
flags["fiscal"] = released((ttm.diff(12) > 0).astype(float).where(ttm.diff(12).notna()), "deficit")
m2y = monthly("M2REAL").pct_change(12, fill_method=None)
flags["m2"] = released((m2y.diff(12) < 0).astype(float).where(m2y.diff(12).notna()), "m2")
oil = monthly("WTISPLC")
flags["oil"] = released((oil.diff(12) > 0).astype(float).where(oil.diff(12).notna()), "oil")
cpi = monthly("CPIAUCSL").reindex(pd.date_range("1959-01-01", END, freq="MS")).ffill(limit=1)
cpiy = cpi.pct_change(12, fill_method=None)
flags["cpi"] = released((cpiy.diff(12) > 0).astype(float).where(cpiy.diff(12).notna()), "cpi")
ahe, ces = monthly("AHETPI"), monthly("CES0500000003")
rw = (ces / cpi).pct_change(12, fill_method=None).combine_first((ahe / cpi).pct_change(12, fill_method=None))
flags["rwage"] = released((rw < 0).astype(float).where(rw.notna()), "cpi")  # needs both wages and CPI
count = flags.sum(axis=1, min_count=8)
me = count.groupby(count.index.to_period("M")).transform("last")  # count at that month's end
month_end_count = count.groupby(count.index.to_period("M")).last()
prev1 = pd.Series(month_end_count.shift(1).reindex(count.index.to_period("M")).values, index=count.index)
prev2 = pd.Series(month_end_count.shift(2).reindex(count.index.to_period("M")).values, index=count.index)
fci_d = (prev2 + prev1 + count) / 3

# ---- other votes, daily
core = monthly("CPILFESL").reindex(pd.date_range("1957-01-01", END, freq="MS")).ffill(limit=1)
core_y = released(core.pct_change(12, fill_method=None) * 100, "core")
rr = on_days(dly("DFF")) - core_y
nf = d.daily("NFCI").copy(); nf.index = nf.index + pd.Timedelta(days=5); nf = on_days(nf[nf.index < END])
tb = on_days(dly("DTB3"))
V = pd.DataFrame({"F": (fci_d < 6).astype(float).where(fci_d.notna()),
                  "R": (rr < 2).astype(float).where(rr.notna()),
                  "C": ((y10 - tb) > 0).astype(float).where((y10 - tb).notna()),
                  "N": (nf < 0).astype(float).where(nf.notna())}, index=days)
cash = tb / 100 / 252

def run(eq, pos_signal, cost=0.001, a="1987-01-01", b=None):
    p = px[eq]; r = p.pct_change()
    pos = pos_signal.reindex(p.index).shift(2)          # decided at close D, traded at close D+1
    to = pos.diff().abs().fillna(0)
    c = cash.reindex(p.index)
    ret = (pos * r + (1 - pos) * c - cost * to)
    msk = pos.notna() & r.notna() & (p.index >= a) & ((p.index <= b) if b else True)
    ret, pos, to, c = ret[msk], pos[msk], to[msk], c[msk]
    eq_ = (1 + ret).cumprod(); yrs = len(ret) / 252
    m = (1 + ret).resample("ME").prod() - 1; mc = (1 + c).resample("ME").prod() - 1
    return dict(cagr=eq_.iloc[-1] ** (1 / yrs) - 1, vol=ret.std() * 252 ** .5,
                sharpe=(m - mc).mean() * 12 / (m.std() * 12 ** .5), maxdd=(eq_ / eq_.cummax() - 1).min(),
                exposure=pos.mean(), trades_yr=(to > 1e-9).sum() / yrs, turnover_yr=to.sum() / yrs)

def trend_daily(eq, kind, band=0.0):
    p = px[eq]
    if kind == "200d":
        ma = p.rolling(200).mean()
    else:  # 10-month average of month-end closes, fixed during the month (last completed months)
        mc = p.groupby(p.index.to_period("M")).last()
        ma10 = mc.rolling(10).mean().shift(1)  # known at the start of each month
        ma = pd.Series(ma10.reindex(p.index.to_period("M")).values, index=p.index)
    if band == 0:
        return (p > ma).astype(float).where(ma.notna())
    up, dn = p > ma * (1 + band), p < ma * (1 - band)  # hysteresis: switch only outside the band
    s = pd.Series(np.where(up, 1.0, np.where(dn, 0.0, np.nan)), index=p.index)
    return s.ffill().where(ma.notna())

def trend_monthly(eq):
    p = px[eq]; mc = p.groupby(p.index.to_period("M")).last(); ma = mc.rolling(10).mean()
    t = (mc > ma).astype(float).where(ma.notna())
    return t

def volscale_daily(eq, window=21):
    lr = np.log(px[eq]).diff()
    return (0.20 / (lr.rolling(window).std() * 252 ** .5)).clip(upper=1.0)

def thirds(x):
    return (x * 3).round() / 3

def monthly_to_daily(sig_m, eq, trade_day=2):
    """Monthly signal (by month) -> daily position switching on trading day `trade_day` of the next month,
    expressed as a 'decision' series compatible with run()'s 2-day shift."""
    p = px[eq]; per = p.index.to_period("M")
    k = pd.Series(np.arange(len(p)), index=p.index).groupby(per).cumcount()
    cur = pd.Series(sig_m.reindex(per - 1).values, index=p.index)
    old = pd.Series(sig_m.reindex(per - 2).values, index=p.index)
    held = pd.Series(np.where(k.values < trade_day, old.values, cur.values), index=p.index)
    return held.shift(-2)  # run() shifts by 2

# monthly reference: the built suite v2 from month-end data (FCI and votes sampled at month end)
def month_end(s, eq):
    s = s.reindex(px[eq].index); return s.groupby(s.index.to_period("M")).last()

PER = {"NDX 1987-2004": ("NDX", "1987-01-01", "2004-12-31"), "NDX 2005-26": ("NDX", "2005-01-01", None),
       "NDX 1987-2026": ("NDX", "1987-01-01", None)}
rows = {}
for per, (eq, a, b) in PER.items():
    Fm, Rm, Cm, Nm = (month_end(V[k], eq) for k in "FRCN")
    Tm = trend_monthly(eq)
    vs_m = (0.20 / (np.log(px[eq]).diff().groupby(px[eq].index.to_period("M")).std() * 252 ** .5)).clip(upper=1)
    s2m = thirds((Tm + (Fm + Rm) / 2 + (Cm + Nm) / 2) / 3 * vs_m)
    rows[(per, "monthly: trend only")] = run(eq, monthly_to_daily(Tm, eq), a=a, b=b)
    rows[(per, "monthly: live rule")] = run(eq, monthly_to_daily(Fm * Tm, eq), a=a, b=b)
    rows[(per, "monthly: suite v2 (built)")] = run(eq, monthly_to_daily(s2m, eq), a=a, b=b)
    vs = volscale_daily(eq)
    for kind in ["10m MA", "200d"]:
        for band in [0.0, 0.01, 0.02, 0.03]:
            T = trend_daily(eq, kind, band); tag = f"{kind}, band {band:.0%}"
            rows[(per, f"daily: trend only ({tag})")] = run(eq, T, a=a, b=b)
            rows[(per, f"daily: live rule ({tag})")] = run(eq, V["F"].reindex(T.index) * T, a=a, b=b)
            fam = (T + (V["F"] + V["R"]).reindex(T.index) / 2 + (V["C"] + V["N"]).reindex(T.index) / 2) / 3
            rows[(per, f"daily: suite v2 ({tag})")] = run(eq, thirds(fam * vs), a=a, b=b)
    # hybrid: daily trend (10m MA, 2% band) and daily data, but the vol scaler and exposure reviewed monthly
out = pd.DataFrame(rows).T
out.to_csv("daily_vs_monthly.csv")
# unseen-period check for trend alone (Composite 1972-86)
t_rows = {}
for kind in ["10m MA", "200d"]:
    for band in [0.0, 0.02]:
        t_rows[f"daily trend {kind}, band {band:.0%}"] = run("COMP", trend_daily("COMP", kind, band), a="1972-01-01", b="1986-12-31")
t_rows["monthly trend"] = run("COMP", monthly_to_daily(trend_monthly("COMP"), "COMP"), a="1972-01-01", b="1986-12-31")
pd.DataFrame(t_rows).T.to_csv("comp_trend_1972_86.csv")
fci_d.rename("fci_daily").to_csv("fci_daily.csv")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(out[["cagr", "vol", "sharpe", "maxdd", "exposure", "trades_yr", "turnover_yr"]].round(3).to_string())
print(pd.DataFrame(t_rows).T[["cagr", "sharpe", "maxdd", "trades_yr"]].round(3).to_string())
print("FCI daily, last 10 trading days:", fci_d.dropna().iloc[-10:].round(2).to_dict())
