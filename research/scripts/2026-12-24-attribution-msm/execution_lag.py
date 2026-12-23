"""What if trades happen on the ~20th of the next month (when the dashboard rebuilds) instead of at month end?

The signal for month t uses only data published by the end of t. The backtest trades at the close of t.
Here the old position is held until trading day ~14 of t+1 (about the 20th), then the new one."""
from common import *

px = d.daily("NASDAQ100"); px = px[px.index < d.end]
r = px.pct_change().dropna()
cash_d = (d.m("TB3MS") / 100 / 252)
F, C, R, N = VOTES["FCI"], VOTES["curve"], VOTES["real rate"], VOTES["NFCI"]
T = lab.trend["NDX"]; vs = volscale("NDX")
sigs = {"live rule": F * T, "suite v2": ((T + (F + R) / 2 + (C + N) / 2) / 3 * vs / (1 / 3)).round() / 3,
        "trend only": T}

def run(sig, delay_days):
    month = r.index.to_period("M").to_timestamp()
    prev = month - pd.offsets.MonthBegin(1)
    k = r.groupby(month).cumcount()  # trading day within month, 0-based
    new = sig.reindex(prev).values           # decided at end of previous month
    old = sig.reindex(prev - pd.offsets.MonthBegin(1)).values
    pos = np.where(k.values < delay_days, old, new)
    c = cash_d.reindex(month).values
    to = np.abs(np.diff(np.r_[np.nan, pos])); to = np.nan_to_num(to)
    ret = pd.Series(pos * r.values + (1 - pos) * c - 0.001 * to, index=r.index)
    return ret[~np.isnan(pos)].loc["1987":]

rows = {}
for k, s in sigs.items():
    for lab_, dly in [("trade at month end (backtest)", 0), ("trade ~3rd business day", 2), ("trade ~20th (current schedule)", 14)]:
        x = run(s, dly); m = (1 + x).resample("ME").prod() - 1
        cm = cash_d.reindex(m.index.to_period("M").to_timestamp()).values * 21
        eq = (1 + x).cumprod()
        rows[(k, lab_)] = dict(cagr=eq.iloc[-1] ** (252 / len(x)) - 1, sharpe=((m - cm).mean() * 12) / (m.std() * 12 ** .5),
                               maxdd=(eq / eq.cummax() - 1).min())
out = pd.DataFrame(rows).T; out.to_csv("execution_lag.csv")
print(out.round(3).to_string())
