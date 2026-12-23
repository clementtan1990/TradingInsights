"""Batch 3: credit/banking stress, real policy rate level, Chicago Fed NFCI.

    REPO=/path/to/TradingInsights python $REPO/research/scripts/2026-12-23-stress-candidates/run.py
Needs fci_1970.csv from ../2026-12-23-fci-methodology/. Writes scorecard.csv, details.txt,
suites.csv and episodes.csv to the current directory.
"""
import os, sys
REPO = os.environ.get("REPO", ".")
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from research.lib.harness import Lab, Data, PERIODS

d = Data()
fci = pd.read_csv(os.path.join(REPO, "research/scripts/2026-12-23-fci-methodology/fci_1970.csv"),
                  index_col=0, parse_dates=True).iloc[:, 0]
lab = Lab(d, fci=fci)


def weekly_known(code, delay_days=5):
    """Weekly series as of each month end: an observation dated Friday is published the next Wednesday."""
    s = d.daily(code).copy()
    s.index = s.index + pd.Timedelta(days=delay_days)
    s = s[s.index < d.end]
    m = s.groupby(s.index.to_period("M")).last()
    m.index = m.index.to_timestamp()
    return m


def real_policy_rate():
    """Fed funds (monthly average, known at month end) less core CPI inflation (1-month release lag)."""
    core = d.m("CPILFESL", lag=1)
    return d.m("FEDFUNDS", how="mean") - core.pct_change(12, fill_method=None) * 100


def sloos():
    """Net % of banks tightening C&I standards. Survey month = quarter's first month; published the next month."""
    s = d.daily("DRTSCILM")
    m = s.resample("MS").ffill()
    return m.reindex(pd.date_range(m.index.min(), d.end - pd.offsets.MonthBegin(1), freq="MS")).ffill().shift(2)


def ebp():
    """Gilchrist-Zakrajsek excess bond premium (Fed CSV), monthly, 1-month lag. None if not downloadable."""
    f = d.cache / "ebp.csv"
    if not f.exists():
        try:
            import urllib.request
            with urllib.request.urlopen("https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv", timeout=60) as r:
                f.write_bytes(r.read())
        except Exception as e:  # host not reachable in this environment
            print("EBP unavailable:", e)
            return None
    df = pd.read_csv(f, parse_dates=["date"]).set_index("date")
    s = df["ebp"]; s.index = s.index.to_period("M").to_timestamp()
    return s[s.index < d.end].shift(1)


RR = real_policy_rate()
NFCI, ANFCI, CRED = weekly_known("NFCI"), weekly_known("ANFCI"), weekly_known("NFCICREDIT")
DEF = d.m("BAA", how="mean") - d.m("AAA", how="mean")
EBP = ebp()

CANDIDATES = [
    ("Real policy rate level (FF - core CPI < th)", lambda L, th: L.vote_threshold(RR, th), [1, 2, 3], 2,
     "Taylor (1993); real-rate regime"),
    ("Real policy rate vs own 5y avg (<= avg + 0)", lambda L, n: L.vote_below_ma(RR, n), [36, 60, 84], 60,
     "real rate relative to its recent norm"),
    ("Chicago Fed NFCI level (< th)", lambda L, th: L.vote_threshold(NFCI, th), [-0.25, 0.0, 0.25], 0.0,
     "Brave & Butters (2011)"),
    ("Chicago Fed NFCI trend (<= n-m avg)", lambda L, n: L.vote_below_ma(NFCI, n), [6, 12, 18], 12,
     "Brave & Butters (2011)"),
    ("Chicago Fed adjusted ANFCI level (< th)", lambda L, th: L.vote_threshold(ANFCI, th), [-0.25, 0.0, 0.25], 0.0,
     "Brave & Butters (2011)"),
    ("NFCI credit subindex trend (<= n-m avg)", lambda L, n: L.vote_below_ma(CRED, n), [6, 12, 18], 12,
     "Chicago Fed"),
    ("Default spread Baa-Aaa trend (<= n-m avg)", lambda L, n: L.vote_below_ma(DEF, n), [6, 12, 18], 12,
     "Fama & French (1989)"),
    ("Bank lending standards SLOOS C&I (< th net %)", lambda L, th: L.vote_threshold(sloos(), th), [10, 20, 30], 20,
     "Lown & Morgan (2006)"),
]
if EBP is not None:
    CANDIDATES += [
        ("Excess bond premium level (< th)", lambda L, th: L.vote_threshold(EBP, th), [0.0, 0.25, 0.5], 0.25,
         "Gilchrist & Zakrajsek (2012)"),
        ("Excess bond premium trend (<= n-m avg)", lambda L, n: L.vote_below_ma(EBP, n), [6, 12, 18], 12,
         "Gilchrist & Zakrajsek (2012)"),
    ]

rows, details, votes = [], [], {}
for name, fn, grid, default, src in CANDIDATES:
    print("evaluating", name, flush=True)
    res = lab.evaluate(name, fn, grid, default)
    row = res.row(); row["source"] = src
    rows.append(row); details.append(res.summary()); votes[name] = fn(lab, default)
sc = pd.DataFrame(rows).set_index("candidate")
sc.to_csv("scorecard.csv")
open("details.txt", "w").write("\n\n".join(details))

SHORT = {n: f"c{i+1}" for i, (n, *_ ) in enumerate(CANDIDATES)}
# ---- which crashes each vote flags: off at any point from the peak month to 3 months after it
F, eps = lab.fci_vote, lab.episodes["COMP"]
erows = []
for _, e in eps.iterrows():
    pk, tr = e.peak.to_period("M").to_timestamp(), e.trough.to_period("M").to_timestamp()
    if pk < pd.Timestamp("1972-06-01"):
        continue
    r = {"peak": f"{e.peak:%Y-%m}", "depth": round(e.depth, 2)}
    for k, v in [("FCI", F), ("trend", lab.trend["COMP"])] + list(votes.items()):
        w = v.loc[pk: min(tr, pk + pd.DateOffset(months=3))]
        r[SHORT.get(k, k)] = ("off" if (w < 0.5).any() else "on") if w.notna().any() else "n/a"
    erows.append(r)
ep = pd.DataFrame(erows).set_index("peak"); ep.to_csv("episodes.csv")

# ---- suites: suite v1 and the live rule with each candidate added
C = (d.m("GS10") - d.m("TB3MS") > 0).astype(float)
srows = {}
for per, (eq, a, b) in PERIODS.items():
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    VS = (0.20 / rv).clip(upper=1.0); T = lab.trend[eq]
    rnd = lambda x: (x / 0.1).round() * 0.1
    base = {"trend": T, "live: FCI AND trend": F * T, "suite v1": rnd((F + T + C) / 3 * VS)}
    for per_name, sig in base.items():
        m = lab._mask(eq, a, b, F, T, C, VS)
        srows[(per, per_name)] = lab.stats(*lab.backtest(sig, eq), m)
    for name, v in votes.items():
        vv = v.reindex(T.index)
        m = lab._mask(eq, a, b, F, T, C, VS, vv)
        for lab_name, sig in [("live AND cand", F * T * vv), ("suite v1 + cand", rnd((F + T + C + vv) / 4 * VS))]:
            srows[(per, f"{lab_name}: {name[:40]}")] = lab.stats(*lab.backtest(sig, eq), m)
        # baselines on the same months (some candidates start late)
        srows[(per, f"  base live (same months): {name[:40]}")] = lab.stats(*lab.backtest(F * T, eq), m)
        srows[(per, f"  base suite v1 (same months): {name[:40]}")] = lab.stats(*lab.backtest(base["suite v1"], eq), m)
su = pd.DataFrame(srows).T; su.to_csv("suites.csv")

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 60)
print(sc.drop(columns=["source"]).round(2).to_string())
print(ep.to_string())
print("current readings:", {k: float(v.dropna().iloc[-1]) for k, v in votes.items()},
      "RR", round(float(RR.dropna().iloc[-1]), 2), "NFCI", round(float(NFCI.dropna().iloc[-1]), 3))
