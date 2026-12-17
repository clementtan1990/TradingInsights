"""Tactical model for VWRA (Vanguard FTSE All-World UCITS ETF, USD acc).

Question: does the QQQ suite design (trend, FCI, yield curve, volatility scaler),
with the SAME parameters, also help on global equities? Nothing is re-tuned for
VWRA; the parameter grids are shown only as sensitivity checks.

Equity proxies (Yahoo, price indices in USD, no dividends, like the NDX tests):
  MSCI ACWI  ^892400-USD-STRD  daily from 1988  (VWRA tracks FTSE All-World, ~same)
  MSCI World ^990100-USD-STRD  daily from 1972  (developed only; used for 1972-87)

Run from any scratch directory:
    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-17-vwra-model/vwra.py
Needs the Yahoo daily JSON files in ~/.cache/tradinginsights/yahoo (downloaded if missing).
"""
import os, sys, json, datetime, subprocess
REPO = os.environ.get("REPO", "."); sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data
from insights.config import MAPPING
from insights.data import build_monthly_panel
from insights.signals import build_paulsen_fci

Y = os.path.expanduser("~/.cache/tradinginsights/yahoo"); os.makedirs(Y, exist_ok=True)
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=-2208988800&period2=9999999999&interval=1d"

def yahoo_daily(ticker, fname):
    p = f"{Y}/{fname}.json"
    if not os.path.exists(p):
        subprocess.run(["curl", "-s", "-A", "Mozilla/5.0", "-o", p, URL.format(t=ticker.replace("^", "%5E"))], check=True)
    r = json.load(open(p))["chart"]["result"][0]
    idx = pd.to_datetime([datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date() for t in r["timestamp"]])
    s = pd.Series(r["indicators"]["quote"][0]["close"], index=idx).dropna()
    return s[~s.index.duplicated(keep="last")]

d = Data(); END = d.end
daily = {"ACWI": yahoo_daily("^892400-USD-STRD", "MSCI_ACWI"), "WORLD": yahoo_daily("^990100-USD-STRD", "MSCI_WORLD")}
daily = {k: v[v.index < END] for k, v in daily.items()}

def month_end(s):
    m = s.groupby(s.index.to_period("M")).last(); m.index = m.index.to_timestamp(); return m

def vol_month(s):
    lr = np.log(s).diff(); rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp(); return rv

series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, END)
_, _, _, fci = build_paulsen_fci(raw)

lab = Lab(d, fci=fci)
# swap the equities: "NDX" slot -> MSCI ACWI, "COMP" slot -> MSCI World
lab.px = {"NDX": month_end(daily["ACWI"]), "COMP": month_end(daily["WORLD"])}
lab.ret = {k: v.pct_change(fill_method=None) for k, v in lab.px.items()}
lab.trend = {k: lab._trend(v, 10) for k, v in lab.px.items()}

F = lab.fci_vote
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
VS = {k: (0.20 / vol_month(daily[s])).clip(upper=1.0) for k, s in (("NDX", "ACWI"), ("COMP", "WORLD"))}

def fwd_dd(px, h=12):
    v = px.values; out = np.full(len(v), np.nan)
    for i in range(len(v) - h):
        out[i] = v[i + 1:i + 1 + h].min() / v[i] - 1
    return pd.Series(out, index=px.index)

def rules(eq, vt=0.20, n=10):
    T = lab._trend(lab.px[eq], n)
    vs = (vt / vol_month(daily["ACWI" if eq == "NDX" else "WORLD"])).clip(upper=1.0)
    R = {"Buy & hold": pd.Series(1.0, index=lab.px[eq].index), "Trend only": T, "Trend x vol": T * vs,
         "mean(trend, curve) x vol": (T + C) / 2 * vs}
    if eq == "NDX":
        R.update({"Live-style: FCI AND trend": F * T, "Suite v1: mean(FCI, trend, curve) x vol": (F + T + C) / 3 * vs})
    return R

PER = {"World 1972-87 (unseen)": ("COMP", "1972-01", "1987-12"), "ACWI 1988-2004": ("NDX", "1988-01", "2004-12"),
       "ACWI 2005-26": ("NDX", "2005-01", "2026-12"), "ACWI 1988-2026": ("NDX", "1988-01", "2026-12")}
out = {}
for per, (eq, a, b) in PER.items():
    R = rules(eq)
    # common sample per period: every rule live
    m = lab._mask(eq, a, b, *R.values())
    for name, sig in R.items():
        out[(per, name)] = lab.stats(*lab.backtest(sig, eq), m)
tab = pd.DataFrame(out).T
pd.set_option("display.width", 250)
print(tab.round(3).to_string())

# vote diagnostics on ACWI 1988+: AUC for a 20%+ fall within 12 months, and P(fall | on/off)
y = (fwd_dd(lab.px["NDX"]) <= -0.2).astype(float).where(fwd_dd(lab.px["NDX"]).notna()).loc["1988":]
diag = []
for nm, v in {"trend": lab.trend["NDX"], "fci": F, "curve": C, "volscale (cont.)": VS["NDX"]}.items():
    vv = v.reindex(y.index)
    ok = vv.notna() & y.notna()
    on = (vv >= 1) if "vol" in nm else (vv == 1)
    diag.append(dict(vote=nm, auc=round(lab.auc(1 - vv[ok], y[ok]), 3), p_fall_on=round(y[ok & on].mean(), 3),
                     p_fall_off=round(y[ok & ~on].mean(), 3), time_off=round(1 - on[ok].mean(), 3)))
diag = pd.DataFrame(diag).set_index("vote"); print("\nbase rate", round(y.mean(), 3)); print(diag.to_string())

# sensitivity: trend window and vol target, Sharpe by period for the two global candidates
sens = []
for n in (8, 10, 12):
    for vt in (0.12, 0.15, 0.20):
        row = dict(ma=n, vol_target=vt)
        for per, (eq, a, b) in PER.items():
            R = rules(eq, vt, n); m = lab._mask(eq, a, b, *R.values())
            for nm in ("Trend only", "mean(trend, curve) x vol", "Trend x vol"):
                row[f"{nm} | {per}"] = lab.stats(*lab.backtest(R[nm], eq), m).get("sharpe")
        sens.append(row)
sens = pd.DataFrame(sens); print("\n", sens.round(2).T.to_string())

# bootstrap on ACWI 1988-2026 and World 1972-2026: candidate vs trend
boots = {}
for eq, a in (("NDX", "1988-01"), ("COMP", "1972-01")):
    R = rules(eq); m = lab._mask(eq, a, "2026-12", *R.values())
    rt, _ = lab.backtest(R["Trend only"], eq)
    for nm in ("mean(trend, curve) x vol", "Trend x vol") + (("Suite v1: mean(FCI, trend, curve) x vol",) if eq == "NDX" else ()):
        rc, _ = lab.backtest(R[nm], eq); boots[(eq, nm)] = lab._sharpe_diff_boot(rc, rt, m)
for k, v in boots.items(): print("boot vs trend", k, v)

tab.to_csv("periods.csv"); diag.to_csv("votes.csv"); sens.to_csv("sensitivity.csv")
pd.Series({str(k): v for k, v in boots.items()}).to_csv("bootstrap.csv")

# VWRA vs index tracking check (VWRA.L adjusted close, monthly), 2019+
try:
    v = yahoo_daily("VWRA.L", "VWRA_L")
    j = pd.concat([month_end(v), lab.px["NDX"]], axis=1).dropna().pct_change().dropna()
    print("\nVWRA vs MSCI ACWI monthly return corr %.3f over %d months" % (j.corr().iloc[0, 1], len(j)))
except Exception as e:
    print("VWRA check failed:", e)
