"""Shared data and backtest helpers for the valuation and dual-momentum tests.

Data (all cached in ~/.cache/tradinginsights):
  Shiller S&P 500 monthly (raw.githubusercontent.com/datasets/s-and-p-500): real price, earnings, CPI
  FRED BOGZ1FL153064486Q: households' corporate equities as % of total financial assets (quarterly, Z.1)
  Yahoo daily: ^GSPC (1928+), MSCI World (1972+), MSCI ACWI (1988+), SPY/EFA adjusted (2001+)
  FRED NASDAQ100, TB3MS, GS10 via research/lib/harness.Data
Release lags: Shiller earnings 6 months; Z.1 quarter available 5 months after the quarter's
first month (Q3 = Jul label -> usable from the December signal); prices none.
"""
import os, sys, json, datetime, subprocess
REPO = os.environ.get("REPO", "."); sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Data

C = os.path.expanduser("~/.cache/tradinginsights")
Y = f"{C}/yahoo"
COST = 0.001
d = Data(); END = d.end   # first day of the current (partial) month: excluded


def _get(url, path):
    if not os.path.exists(path):
        subprocess.run(["curl", "-s", "-A", "Mozilla/5.0", "-o", path, url], check=True)
    return path


def yahoo(ticker, fname, adjusted=False):
    q = "&events=div%7Csplit&includeAdjustedClose=true" if adjusted else ""
    p = _get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker.replace('^', '%5E')}?period1=-2208988800&period2=9999999999&interval=1d{q}", f"{Y}/{fname}.json")
    r = json.load(open(p))["chart"]["result"][0]
    idx = pd.to_datetime([datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date() for t in r["timestamp"]])
    col = r["indicators"]["adjclose"][0]["adjclose"] if adjusted else r["indicators"]["quote"][0]["close"]
    s = pd.Series(col, index=idx, dtype=float).dropna()
    s = s[~s.index.duplicated(keep="last")]
    return s[s.index < END]


def month_end(s):
    m = s.groupby(s.index.to_period("M")).last(); m.index = m.index.to_timestamp(); return m


def vol_month(s):
    lr = np.log(s).diff(); rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp(); return rv


# ---------------------------------------------------------------- prices
SPX_D = yahoo("^GSPC", "GSPC_daily")
PX = {
    "SPX": month_end(SPX_D),
    "NDX": d.m("NASDAQ100"),
    "ACWI": month_end(yahoo("^892400-USD-STRD", "MSCI_ACWI")),
    "WORLD": month_end(yahoo("^990100-USD-STRD", "MSCI_WORLD")),
    "SPY": month_end(yahoo("SPY", "SPY_adj", adjusted=True)),
    "EFA": month_end(yahoo("EFA", "EFA_adj", adjusted=True)),
}
RET = {k: v.pct_change(fill_method=None) for k, v in PX.items()}
CASH = d.m("TB3MS") / 1200
GS10, TB3 = d.m("GS10"), d.m("TB3MS")

# ---------------------------------------------------------------- valuation inputs
sh = pd.read_csv(_get("https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv", f"{C}/shiller.csv"),
                 parse_dates=["Date"]).set_index("Date")
sh = sh[sh.index < END]
REAL_PX = sh["Real Price"]                                   # monthly average, known at month-end
REAL_EPS = sh["Real Earnings"].shift(6)                      # 6-month reporting lag
CAPE = REAL_PX / sh["Real Earnings"].rolling(120).mean().shift(6)
hh_q = d.daily("BOGZ1FL153064486Q")                          # quarterly, labelled by quarter start
hh = hh_q.copy(); hh.index = hh.index + pd.DateOffset(months=5)
HH = hh.resample("MS").last().ffill().reindex(REAL_PX.index).ffill()   # latest published value each month
HH = HH.where(HH.index >= hh.index[0])


def expanding_trend_dev(x: pd.Series, start="1952-01-01", min_months=240):
    """Real-time deviation of log(x) from a log-linear trend fitted only on data up to each month."""
    y = np.log(x.loc[start:].dropna())
    t = np.arange(len(y), dtype=float)
    out = pd.Series(np.nan, index=y.index)
    for i in range(min_months, len(y)):
        b, a = np.polyfit(t[:i + 1], y.values[:i + 1], 1)
        out.iloc[i] = np.exp(y.values[i] - (a + b * t[i])) - 1
    return out


def expanding_pct(x: pd.Series, start="1952-01-01", min_months=240):
    """Real-time percentile of x within its own history since `start`."""
    y = x.loc[start:].dropna()
    return pd.Series([np.nan if i < min_months else (y.values[:i + 1] <= y.values[i]).mean() for i in range(len(y))], index=y.index)


DEV_PX = expanding_trend_dev(REAL_PX)
DEV_EPS = expanding_trend_dev(REAL_EPS)
HH_GAP = HH - HH.loc["1952":].expanding(min_periods=80).mean()   # points above the real-time average since 1952
CAPE_PCT = expanding_pct(CAPE)


# ---------------------------------------------------------------- backtest
def bt(weights: dict, cash=CASH, cost=COST):
    """weights: {asset: monthly weight series decided at month-end t, held in t+1}. Rest in cash."""
    W = pd.DataFrame(weights).shift(1)
    idx = W.index
    R = pd.DataFrame({k: RET[k].reindex(idx) for k in weights})
    c = cash.reindex(idx)
    turnover = W.diff().abs().sum(axis=1)
    ret = (W * R).sum(axis=1, min_count=1) + (1 - W.sum(axis=1)) * c - cost * turnover.fillna(0)
    ok = W.notna().all(axis=1) & R.notna().all(axis=1) & c.notna()
    return ret.where(ok), W.sum(axis=1).where(ok)


def stats(ret, pos, a=None, b=None, cash=CASH):
    m = ret.loc[a:b].dropna().index
    r, p, c = ret[m], pos[m], cash.reindex(m)
    if len(r) < 24:
        return {}
    eq = (1 + r).cumprod(); vol = r.std() * 12 ** 0.5
    return dict(cagr=eq.iloc[-1] ** (12 / len(r)) - 1, vol=vol, sharpe=(r - c).mean() * 12 / vol,
                maxdd=(eq / eq.cummax() - 1).min(), exposure=p.mean(), switches=int((p.diff().abs() > 0).sum()), months=len(r))


def boot(a, b, n=3000, L=24, seed=0, cash=CASH):
    m = a.dropna().index.intersection(b.dropna().index)
    A, B, Cc = a[m].values, b[m].values, cash.reindex(m).values
    rng = np.random.default_rng(seed); k = len(A)
    sh = lambda x, c: (x - c).mean() / x.std() * 12 ** 0.5
    ds = []
    for _ in range(n):
        st = rng.integers(0, k - L, size=k // L + 1)
        ix = np.concatenate([np.arange(s, s + L) for s in st])[:k]
        ds.append(sh(A[ix], Cc[ix]) - sh(B[ix], Cc[ix]))
    return dict(point=round(sh(A, Cc) - sh(B, Cc), 3), p_better=round(float((np.array(ds) > 0).mean()), 2))


def trend(px, n=10):
    ma = px.rolling(n).mean()
    return (px > ma).astype(float).where(ma.notna())


def fwd_dd(px, h=12):
    v = px.values; out = np.full(len(v), np.nan)
    for i in range(len(v) - h):
        out[i] = v[i + 1:i + 1 + h].min() / v[i] - 1
    return pd.Series(out, index=px.index)


def auc(score, y):
    m = score.notna() & y.notna(); s, y = score[m], y[m].astype(bool)
    n1, n0 = y.sum(), (~y).sum()
    if not n1 or not n0:
        return np.nan
    r = s.rank(); return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
