"""Replication of Giordano (2018) 'Ranked Asset Allocation Model' (RAAM), a variant of
Keller & van Putten's Flexible Asset Allocation (FAA), on the 7Twelve ETF universe.

Data: Yahoo Finance daily OHLC + adjusted close, cached in ~/.cache/tradinginsights/yahoo.
Run: python raam.py   (prints results, writes raam_results.csv)
"""
import json, os, datetime
import numpy as np, pandas as pd
CACHE = os.path.expanduser("~/.cache/tradinginsights/yahoo")
RISKY = ["VV", "IJH", "IJR", "EFA", "EEM", "RWR", "DBC", "VAW", "AGG", "TIP", "IGOV"]
CASH = "SHY"
COST = 0.001  # per unit of one-way turnover

def load(t):
    j = json.load(open(f"{CACHE}/{t}.json"))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]; adj = j["indicators"]["adjclose"][0]["adjclose"]
    idx = pd.to_datetime([datetime.datetime.fromtimestamp(x, datetime.timezone.utc).date() for x in j["timestamp"]])
    df = pd.DataFrame({"o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"], "adj": adj}, index=idx).dropna()
    f = df.adj / df.c
    for k in "ohl": df[k] = df[k] * f
    df["c"] = df.adj
    return df[~df.index.duplicated()]

D = {t: load(t) for t in RISKY + [CASH, "SPY", "QQQ"]}
C = pd.DataFrame({t: d.c for t, d in D.items()}).sort_index()
R = C.pct_change(fill_method=None)
month_end = C.groupby(C.index.to_period("M")).tail(1).index
LB = 84  # 4 months of trading days

def atr_state(d, variant):
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(42).mean()
    up = d.c.rolling(63).max().shift() + atr.shift()
    lo = (d.l.rolling(105).max().shift() + atr.shift()) if variant == "as_written" else (d.l.rolling(105).max().shift() - atr.shift())
    sig = pd.Series(np.nan, index=d.index)
    sig[d.h > up] = 2.0; sig[d.l < lo] = -2.0
    return sig.ffill().fillna(0.0)

def factors(t_end, assets):
    win = R.loc[:t_end, assets].iloc[-LB:]
    if len(win) < LB or win.isna().any().any():
        return None
    m = C.loc[:t_end, assets].iloc[-1] / C.loc[:t_end, assets].iloc[-LB - 1] - 1
    # RiskMetrics EWMA vol (lambda 0.94) on daily returns, 10-day smoothed
    rr = R.loc[:t_end, assets].iloc[-250:]
    ew = (rr ** 2).ewm(alpha=0.06).mean() ** 0.5 * np.sqrt(252)
    v = ew.iloc[-10:].mean()
    corr = win.corr()
    c = (corr.sum() - 1) / (len(assets) - 1)
    return m, v, c

ATR = {}
def run(wM=1.0, wV=0.5, wC=0.5, use_T=None, top=5, start="2004-07", end="2026-11", abs_filter=True):
    w_hist, rets, dates = [], [], []
    prev = pd.Series(0.0, index=RISKY + [CASH])
    mes = [d for d in month_end if pd.Timestamp(start) <= d <= pd.Timestamp(end) + pd.offsets.MonthEnd(0)]
    for i, t in enumerate(mes[:-1]):
        assets = [a for a in RISKY if C[a].loc[:t].notna().sum() > 260]  # only ETFs that exist (no interpolation)
        f = factors(t, assets)
        if f is None or len(assets) < top + 1:
            continue
        m, v, c = f
        rank_m = m.rank(ascending=False); rank_v = v.rank(ascending=True); rank_c = c.rank(ascending=True)
        score = wM * rank_m + wV * rank_v + wC * rank_c
        if use_T:
            if use_T not in ATR: ATR[use_T] = {a: atr_state(D[a], use_T) for a in RISKY}
            score = score - pd.Series({a: ATR[use_T][a].loc[:t].iloc[-1] for a in assets})
        score = score + m.rank(ascending=False) / 1000  # tie-break by momentum
        pick = score.nsmallest(top).index
        w = pd.Series(0.0, index=RISKY + [CASH])
        for a in pick:
            if abs_filter and m[a] <= 0: w[CASH] += 1 / top
            else: w[a] += 1 / top
        nxt = mes[i + 1]
        period = R.loc[t:nxt].iloc[1:]
        gross = (1 + period[w.index].fillna(0)).prod() - 1
        r = float((w * gross).sum()) - COST * float((w - prev).abs().sum())  # 0.10% on every buy and every sell
        # drift weights to next month-end
        prev = w * (1 + gross); prev = prev / prev.sum()
        rets.append(r); dates.append(nxt); w_hist.append(w)
    s = pd.Series(rets, index=pd.DatetimeIndex(dates).to_period("M").to_timestamp())
    return s, pd.DataFrame(w_hist, index=s.index)

def bench(tickers, weights=None, start="2004-07", end="2026-11"):
    mr = C[tickers].loc[month_end].pct_change(fill_method=None)
    mr.index = mr.index.to_period("M").to_timestamp()
    mr = mr.loc[pd.Timestamp(start) + pd.offsets.MonthBegin(1): end]
    if weights is None: weights = np.ones(len(tickers)) / len(tickers)
    return (mr.fillna(0) * weights).sum(axis=1)  # monthly rebalanced

TB = None
def stats(r):
    global TB
    if TB is None:
        tb = pd.read_csv(os.path.expanduser("~/.cache/tradinginsights/TB3MS.csv"), index_col=0, parse_dates=True).iloc[:, 0] / 1200
        TB = tb
    r = r.dropna(); cash = TB.reindex(r.index).fillna(0)
    eq = (1 + r).cumprod(); y = len(r) / 12; vol = r.std() * 12 ** .5
    yearly = (1 + r).groupby(r.index.year).prod() - 1
    return dict(cagr=eq.iloc[-1] ** (1 / y) - 1, vol=vol, sharpe=(r - cash).mean() * 12 / vol,
                maxdd=(eq / eq.cummax() - 1).min(), worst_year=yearly.min(), y2008=yearly.get(2008, np.nan), y2022=yearly.get(2022, np.nan), months=len(r))

if __name__ == "__main__":
    pd.set_option("display.width", 220)
    PER = {"paper sample 2004-07..2017-11": ("2004-07", "2017-11"), "post-publication 2017-12..2026-11": ("2017-11", "2026-11"), "full 2004-07..2026-11": ("2004-07", "2026-11")}
    out = {}
    configs = {
        "RAAM (FAA weights, T as written)": dict(use_T="as_written"),
        "RAAM (FAA weights, T standard band)": dict(use_T="standard"),
        "FAA (M1, V.5, C.5, no T)": dict(),
        "Momentum only top5 + abs filter": dict(wV=0, wC=0),
        "RAAM equal weights M=V=C=1, T std": dict(wV=1, wC=1, use_T="standard"),
    }
    full = {k: run(**v) for k, v in configs.items()}
    for per, (a, b) in PER.items():
        sl = lambda s: s.loc[pd.Timestamp(a) + pd.offsets.MonthBegin(1): b]
        for k, (s, w) in full.items():
            out[(per, k)] = stats(sl(s))
        out[(per, "7Twelve equal weight (available ETFs)")] = stats(sl(bench(RISKY + [CASH])))
        out[(per, "SPY")] = stats(sl(bench(["SPY"])))
        out[(per, "QQQ")] = stats(sl(bench(["QQQ"])))
        out[(per, "60/40 SPY/AGG")] = stats(sl(bench(["SPY", "AGG"], np.array([.6, .4]))))
    T = pd.DataFrame(out).T
    print(T[["cagr", "vol", "sharpe", "maxdd", "worst_year", "y2008", "y2022"]].round(3).to_string())
    T.to_csv("raam_results.csv")
    s, w = full["RAAM (FAA weights, T standard band)"]
    to = (w.diff().abs().sum(axis=1) / 2).mean()
    print(f"\nAvg monthly one-way turnover (RAAM std): {to:.0%}; avg cash weight {w[CASH].mean():.0%}; avg # positions changed/month {((w.diff().abs()>1e-9).sum(axis=1)).mean():.1f}")
    print("Latest allocation (signal at", w.index[-1].strftime('%Y-%m'), "):", w.iloc[-1][w.iloc[-1] > 0].round(2).to_dict())
    # parameter neighbourhood on post-publication period
    print("\nNeighbourhood, post-publication Sharpe (lookback fixed 4m):")
    for wV in (0, .5, 1):
        row = []
        for wC in (0, .5, 1):
            s, _ = run(wV=wV, wC=wC, use_T="standard"); row.append(round(stats(s.loc["2017-12":])["sharpe"], 2))
        print(f"  wV={wV}: wC=0/.5/1 ->", row)
    for top in (3, 4, 6):
        s, _ = run(top=top, use_T="standard"); print(f"  top{top}: full {stats(s)['sharpe']:.2f}, post-pub {stats(s.loc['2017-12':])['sharpe']:.2f}")
