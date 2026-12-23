"""Q1: does an FCI look-back help in the live rule and the suites?
Q2: what did the curve, real rate and NFCI votes each avoid (and cost)?"""
from common import *

ALL = ["FCI", "curve", "real rate", "NFCI"]
rows = {}
for per, (eq, a, b) in PERIODS.items():
    T = lab.trend[eq]
    m = lab._mask(eq, a, b, fci_vote(18), T, *VOTES.values(), volscale(eq))
    for L in [1, 6, 12, 18]:
        rows[(per, f"live rule, FCI look-back {L}m")] = lab.stats(*lab.backtest(fci_vote(L) * T, eq), m)
        rows[(per, f"suite v1, FCI look-back {L}m")] = lab.stats(*lab.backtest(suite(eq, ["FCI", "curve"], fci_L=L), eq), m)
        rows[(per, f"suite v2, FCI look-back {L}m")] = lab.stats(*lab.backtest(suite(eq, ALL, fci_L=L), eq), m)
lb = pd.DataFrame(rows).T; lb.to_csv("fci_lookback_in_rules.csv")

# leave-one-out from suite v2 (trend + 4 votes): contribution of each vote
loo = {}
for per, (eq, a, b) in PERIODS.items():
    m = lab._mask(eq, a, b, *VOTES.values(), lab.trend[eq], volscale(eq))
    full = lab.stats(*lab.backtest(suite(eq, ALL), eq), m)
    for v in ALL:
        s = lab.stats(*lab.backtest(suite(eq, [x for x in ALL if x != v]), eq), m)
        loo[(per, v)] = {k: full[k] - s[k] for k in ("cagr", "sharpe", "maxdd", "exposure")}
loo = pd.DataFrame(loo).T; loo.to_csv("leave_one_out.csv")

# per crash: return of suite v2 vs suite v2 without each vote, peak month to trough month
crash = []
for _, e in lab.episodes["COMP"].iterrows():
    pk, tr = e.peak.to_period("M").to_timestamp(), e.trough.to_period("M").to_timestamp()
    if pk < pd.Timestamp("1972-06-01"): continue
    eq = "NDX" if pk >= pd.Timestamp("1987-01-01") else "COMP"
    r = lab.ret[eq].loc[pk + pd.DateOffset(months=1): tr]; c = lab.cash.reindex(r.index)
    def ret(sig):
        pos = sig.shift(1).reindex(r.index); return (1 + pos * r + (1 - pos) * c).prod() - 1
    row = {"peak": f"{pk:%Y-%m}", "market": (1 + r).prod() - 1, "suite v2": ret(suite(eq, ALL))}
    for v in ALL:
        row[f"gain from {v}"] = row["suite v2"] - ret(suite(eq, [x for x in ALL if x != v]))
    # what each vote said at the peak month
    for v in ALL:
        row[f"{v} at peak"] = VOTES[v].get(pk, np.nan)
    crash.append(row)
crash = pd.DataFrame(crash).set_index("peak"); crash.to_csv("crash_attribution.csv")

# cost outside crashes: excess return given up in months that are not inside a peak-to-trough window
inside = pd.Series(False, index=lab.ret["NDX"].index)
for _, e in lab.episodes["NDX"].iterrows():
    inside.loc[e.peak.to_period("M").to_timestamp(): e.trough.to_period("M").to_timestamp()] = True
cost = {}
r = lab.ret["NDX"].loc["1987":]; c = lab.cash.reindex(r.index); ins = inside.reindex(r.index).fillna(False)
full = suite("NDX", ALL).shift(1).reindex(r.index)
for v in ALL:
    wo = suite("NDX", [x for x in ALL if x != v]).shift(1).reindex(r.index)
    diff = (full - wo) * (r - c)
    cost[v] = {"in crashes (sum)": diff[ins].sum(), "outside crashes (sum)": diff[~ins].sum(),
               "avg exposure change": (full - wo).mean()}
cost = pd.DataFrame(cost).T; cost.to_csv("crash_vs_noncrash_ndx.csv")

pd.set_option("display.width", 230)
print(lb[["cagr", "sharpe", "maxdd", "exposure"]].round(3).to_string())
print(loo.round(3).to_string())
print((crash.iloc[:, :6] * 100).round(0).join(crash.iloc[:, 6:]).to_string())
print(cost.round(3).to_string())
