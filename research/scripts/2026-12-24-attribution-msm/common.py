"""Shared votes for the attribution and Main Street Meter scripts."""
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
    s = d.daily(code).copy(); s.index = s.index + pd.Timedelta(days=delay_days); s = s[s.index < d.end]
    m = s.groupby(s.index.to_period("M")).last(); m.index = m.index.to_timestamp(); return m


def fci_vote(L=1):
    hit = (fci >= 6).astype(float).where(fci.notna())
    return 1 - hit.rolling(L, min_periods=L).max()


RR = d.m("FEDFUNDS", how="mean") - d.m("CPILFESL", lag=1).pct_change(12, fill_method=None).ffill(limit=1) * 100
NF = weekly_known("NFCI")
VOTES = {
    "FCI": fci_vote(1),
    "curve": (d.m("GS10") - d.m("TB3MS") > 0).astype(float),
    "real rate": (RR < 2).astype(float).where(RR.notna()),
    "NFCI": (NF < 0).astype(float).where(NF.notna()),
}


def volscale(eq):
    code = {"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq]
    dd = d.daily(code); dd = dd[dd.index < d.end]; lr = np.log(dd).diff()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252); rv.index = rv.index.to_timestamp()
    return (0.20 / rv).clip(upper=1.0)


def suite(eq, names, extra=None, fci_L=1):
    """mean(trend + named votes) x vol scaler, rounded to 10%."""
    vs = dict(VOTES, **(extra or {}))
    vs["FCI"] = fci_vote(fci_L)
    parts = [lab.trend[eq]] + [vs[n] for n in names]
    return ((sum(parts) / len(parts) * volscale(eq)) / 0.1).round() * 0.1


def main_street_meter():
    """Consumer confidence / unemployment rate, on the UMich scale.

    UMich sentiment is monthly from 1978 (quarterly before); the OECD US confidence index (monthly
    1960-2024, built from UMich) fills months UMich lacks, mapped to the UMich scale by a linear fit on
    1978-2024. Both inputs and unemployment are taken with a 1-month lag (released the next month)."""
    um = d.m("UMCSENT"); oe = d.m("CSCICP03USM665S")
    j = pd.concat([um, oe], axis=1, keys=["um", "oe"]).dropna()
    b, a = np.polyfit(j["oe"], j["um"], 1)
    conf = um.combine_first(a + b * oe)
    msm = (conf / d.m("UNRATE")).shift(1)
    return msm


def realtime_pct(x, min_months=120):
    """Percentile rank of each month within all history up to that month."""
    v = x.dropna()
    out = pd.Series(np.nan, index=x.index)
    vals = v.values
    for i in range(min_months, len(v)):
        out[v.index[i]] = (vals[: i + 1] <= vals[i]).mean()
    return out
