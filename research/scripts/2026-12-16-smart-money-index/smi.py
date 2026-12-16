"""Smart Money Index (SMI): feasibility and a daily proxy run through the standard harness.

The classic SMI (Lynn Elgin / Don Hays) needs Dow prices at 10:00 and 15:00 ET every day
for decades. Free sources only reach back 60 days (30m bars) or 730 days (60m bars) on
Yahoo, so the true SMI cannot be backtested here. We test the closest daily analogue,
which is also the form in the academic literature (Lou, Polk & Skouras 2019; Cliff,
Cooper & Gulen 2008): the gap between intraday (open->close) and overnight
(prev close->open) returns.

    proxy_t = proxy_{t-1} + log(close/open) - log(open/prev close)

Rising proxy = the session itself is stronger than the overnight gap ("smart money buying
into the close"). The line trends structurally (most of the equity premium is earned
overnight), so votes compare it with its own moving average.

Run from any scratch directory:
    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-16-smart-money-index/smi.py
Needs the Yahoo daily files in ~/.cache/tradinginsights/yahoo (IDX_IXIC, IDX_DJI, SPY, QQQ)
and the FRED cache used by research/lib/harness.py.
"""
import os, sys, json, datetime
REPO = os.environ.get("REPO", "."); sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data, PERIODS
from insights.config import MAPPING
from insights.data import build_monthly_panel
from insights.signals import build_paulsen_fci

Y = os.path.expanduser("~/.cache/tradinginsights/yahoo")

def yahoo(name):
    j = json.load(open(f"{Y}/{name}.json"))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    idx = pd.to_datetime([datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date() for t in j["timestamp"]])
    df = pd.DataFrame({"o": q["open"], "c": q["close"]}, index=idx).dropna()
    return df[~df.index.duplicated(keep="last")]

def legs(df):
    on = np.log(df.o / df.c.shift())
    intra = np.log(df.c / df.o)
    ok = (df.o != df.c.shift())  # drop days where the open is just a copy of the last close
    return on.where(ok), intra.where(ok)

d = Data()
END = d.end  # first day of the current (partial) month: excluded

proxies = {}
for name in ("IDX_IXIC", "IDX_DJI", "SPY", "QQQ"):
    df = yahoo(name); df = df[df.index < END]
    on, intra = legs(df)
    daily = (intra - on).fillna(0).cumsum()
    m = daily.groupby(daily.index.to_period("M")).last(); m.index = m.index.to_timestamp()
    proxies[name] = dict(line=m, on=on, intra=intra)

# ---- 0. descriptive: where does the return come from?
print("== Overnight vs intraday, annualised log return ==")
for name, p in proxies.items():
    for a, b in (("1971", "1986"), ("1987", "2004"), ("2005", "2026")):
        on, it = p["on"].loc[a:b].dropna(), p["intra"].loc[a:b].dropna()
        if len(on) > 500:
            print(f"{name:9s} {a}-{b}: overnight {on.mean()*252:+.1%}  intraday {it.mean()*252:+.1%}  days {len(on)}")

fci = None
series = {n: d.daily(c) for n, c in MAPPING.items()}
raw, _ = build_monthly_panel(series, END)
_, _, _, fci = build_paulsen_fci(raw)
lab = Lab(d, fci=fci)

def above_ma(line, n):
    ma = line.rolling(n).mean()
    return (line > ma).astype(float).where(ma.notna())

def smi_ma(src_ndx):
    # COMP periods always use the Nasdaq Composite proxy (the only one back to 1971)
    return lambda L, n: {"COMP": above_ma(proxies["IDX_IXIC"]["line"], n),
                         "NDX": above_ma(proxies[src_ndx]["line"], n)}

def smi_mom(L, n):
    f = lambda s: (s > s.shift(n)).astype(float).where(s.shift(n).notna())
    return {"COMP": f(proxies["IDX_IXIC"]["line"]), "NDX": f(proxies["IDX_IXIC"]["line"])}

CANDS = [
    ("SMI proxy (IXIC) > n-m MA", smi_ma("IDX_IXIC"), [6, 12, 18], 12),
    ("SMI proxy (IXIC) n-m change > 0", smi_mom, [3, 6, 12], 6),
]
rows, details = [], []
for name, fn, grid, dflt in CANDS:
    print("evaluating", name, flush=True)
    r = lab.evaluate(name, fn, grid, dflt)
    rows.append(r.row()); details.append(r.summary())

# ---- robustness on cleaner, traded sources (1993+ / 1999+): NDX 1993-2026 only
print("\n== Source robustness: mean(trend, SMI>12m MA) vs trend, NDX, Sharpe ==")
rob = []
for src, a in (("IDX_IXIC", "1993-01"), ("IDX_DJI", "1993-06"), ("SPY", "1994-01"), ("QQQ", "2000-03")):
    for n in (6, 12, 18):
        v = above_ma(proxies[src]["line"], n)
        T = lab.trend["NDX"]
        for per_a, per_b in ((a, "2004-12"), ("2005-01", "2026-12")):
            msk = lab._mask("NDX", per_a, per_b, v, T)
            s1 = lab.stats(*lab.backtest((T + v) / 2, "NDX"), msk)
            s0 = lab.stats(*lab.backtest(T, "NDX"), msk)
            rob.append(dict(src=src, n=n, period=f"{per_a[:4]}-{per_b[:4]}", trend=s0["sharpe"], mean_trend_smi=s1["sharpe"],
                            d=s1["sharpe"] - s0["sharpe"], dd_trend=s0["maxdd"], dd_combo=s1["maxdd"]))
rob = pd.DataFrame(rob)
print(rob.round(2).to_string(index=False))

# ---- as a 4th vote in suite v1 (NDX 1987-2026, both sub-periods)
print("\n== Suite v1 with and without SMI (NDX) ==")
def volscale():
    dd = d.daily("NASDAQ100"); dd = dd[dd.index < END]
    lr = np.log(dd).diff(); rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    return (0.20 / rv).clip(upper=1.0)
VS = volscale()
F, T = lab.fci_vote, lab.trend["NDX"]
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
S = above_ma(proxies["IDX_IXIC"]["line"], 12)
suite_rows = {}
for a, b in (("1987-01", "2004-12"), ("2005-01", "2026-12"), ("1987-01", "2026-12")):
    m = lab._mask("NDX", a, b, F, T, C, S, VS)
    for lab_, sig in [("trend", T), ("live FCI AND trend", F * T), ("suite v1", (F + T + C) / 3 * VS),
                      ("suite v1 + SMI", (F + T + C + S) / 4 * VS)]:
        st = lab.stats(*lab.backtest(sig, "NDX"), m)
        suite_rows[(f"{a[:4]}-{b[:4]}", lab_)] = st
suite = pd.DataFrame(suite_rows).T
print(suite.round(3).to_string())
r4, _ = lab.backtest((F + T + C + S) / 4 * VS, "NDX"); r3, _ = lab.backtest((F + T + C) / 3 * VS, "NDX")
m = lab._mask("NDX", "1987-01", "2026-12", F, T, C, S, VS)
boot = lab._sharpe_diff_boot(r4, r3, m)
print("bootstrap suite+SMI vs suite v1:", boot)

# ---- current reading
print("\n== Latest readings ==")
for src in ("IDX_IXIC", "IDX_DJI", "SPY", "QQQ"):
    line = proxies[src]["line"]
    print(src, line.index[-1].date(), "vote(12m MA) =", above_ma(line, 12).iloc[-1],
          " 3m change:", round(float(line.iloc[-1] - line.iloc[-4]), 4))

sc = pd.DataFrame(rows).set_index("candidate")
sc.to_csv("scorecard.csv"); rob.to_csv("robustness.csv"); suite.to_csv("suite.csv")
open("details.txt", "w").write("\n\n".join(details) + f"\n\nbootstrap suite+SMI vs suite v1: {boot}\n")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(sc.round(2).to_string())
