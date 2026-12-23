"""Suite v2 (families, thirds): how much trading the vol scaler adds, and what it costs.

Cost per unit of turnover (one side of a 100% switch):
  Syfe ~0.03% (USD 0 commission + ~0.02% spread + SEC fee on sells), FSMOne ~0.02% spread + USD 3.80 per
  order, the backtest default 0.10%, and a punitive 0.25%. Account: 50 QQQ at about USD 630 = USD 31.6k."""
from common import *

ACCOUNT = 31_600
F, C, R, N = VOTES["FCI"], VOTES["curve"], VOTES["real rate"], VOTES["NFCI"]
rnd = lambda x, st: (x / st).round() * st

def realised(eq, window):
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    g = lr.groupby(lr.index.to_period("M"))
    ss, n = g.apply(lambda x: (x ** 2).sum()), g.count()
    rv = np.sqrt(ss.rolling(window).sum() / n.rolling(window).sum() * 252); rv.index = rv.index.to_timestamp()
    return rv

def variants(eq):
    T = lab.trend[eq]; fs = (T + (F + R) / 2 + (C + N) / 2) / 3
    vs1 = (0.20 / realised(eq, 1)).clip(upper=1); vs3 = (0.20 / realised(eq, 3)).clip(upper=1)
    return {"no vol scaler": rnd(fs, 1 / 3), "vol scaler, 1-month vol (built)": rnd(fs * vs1, 1 / 3),
            "vol scaler, 3-month vol": rnd(fs * vs3, 1 / 3), "live rule": F * T}

def bt(sig, eq, cost):
    r = lab.ret[eq]; pos = sig.reindex(r.index).shift(1); to = pos.diff().abs().fillna(0)
    c = lab.cash.reindex(r.index)
    return (pos * r + (1 - pos) * c - cost * to).where(pos.notna()), pos, to

rows = {}
for per, (eq, a, b) in {"NDX 1987-2026": ("NDX", "1987-01", "2026-12"), "NDX 2005-26": ("NDX", "2005-01", "2026-12")}.items():
    for k, sig in variants(eq).items():
        m = lab._mask(eq, a, b, sig)
        r0, pos, to = bt(sig, eq, 0.0)
        yrs = m.sum() / 12
        row = {"trades/yr": float((to[m] > 0).sum() / yrs), "turnover/yr": float(to[m].sum() / yrs)}
        # of the trades, how many come only from the vol scaler (votes unchanged that month)
        for cost, lab_ in [(0.0, "gross"), (0.0003, "Syfe"), (0.001, "0.10%"), (0.0025, "0.25%")]:
            st = lab.stats(*bt(sig, eq, cost)[:2], m)
            row[f"CAGR {lab_}"] = st["cagr"]; row[f"Sharpe {lab_}"] = st["sharpe"]
        row["maxdd"] = lab.stats(r0, pos, m)["maxdd"]
        # FSMOne: USD 3.80 per order + 0.02% spread, on the account size
        fsm_cost_yr = row["trades/yr"] * 3.80 + 0.0002 * row["turnover/yr"] * ACCOUNT
        row["FSMOne USD/yr"] = fsm_cost_yr; row["Syfe USD/yr"] = 0.0003 * row["turnover/yr"] * ACCOUNT
        rows[(per, k)] = row
out = pd.DataFrame(rows).T; out.to_csv("trading_costs.csv")

# trades caused by the vol scaler alone (vote family score unchanged, exposure changed), NDX 1987+
T = lab.trend["NDX"]; fs = (T + (F + R) / 2 + (C + N) / 2) / 3
e = variants("NDX")["vol scaler, 1-month vol (built)"].loc["1987":]
chg = e.diff().abs() > 0
vote_chg = fs.loc["1987":].diff().abs() > 0
print("trades/yr: %.1f, of which vol-only %.1f, vote-driven %.1f" % (chg.sum() / (len(e) / 12),
      (chg & ~vote_chg).sum() / (len(e) / 12), (chg & vote_chg).sum() / (len(e) / 12)))
pd.set_option("display.width", 250)
print(out.round(3).to_string())
