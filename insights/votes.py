"""Indicator votes, suites and the append-only shadow log.

A vote is a monthly Series dated at month-end t, using only data public by the end
of t: 1 = risk-on, 0 = risk-off, NaN while unavailable. A scaler is in [0, 1] and
multiplies exposure. A suite maps votes to a QQQ exposure in [0, 1]; the rest sits
in cash (modelled as T-bills).

The live decision rule is unchanged ("live" = FCI AND trend). Suite v1 is
shadow-tracked: logged every month, never used for the live signal.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import CORE_FLOOR_DISPLAY, EXPOSURE_STEP, FCI_UPPER, TREND_MA_MONTHS, VOL_TARGET

# ---------------------------------------------------------------- votes
VOTES = {
    "trend": dict(family="price", kind="vote", label=f"Nasdaq-100 above its {TREND_MA_MONTHS}-month average"),
    "fci": dict(family="policy", kind="vote", label=f"Paulsen FCI (3m avg) below {FCI_UPPER}"),
    "curve": dict(family="rates", kind="vote", label="Yield curve 10y-3m positive (GS10 - TB3MS)"),
    "volscale": dict(family="volatility", kind="scaler", label=f"Vol scaler: min(1, {VOL_TARGET:.0%} / last month's realised vol)"),
}


def compute_votes(panel: pd.DataFrame, fci: pd.Series, ndx_rvol: pd.Series) -> pd.DataFrame:
    """panel: release-lagged monthly panel with nasdaq100, gs10, tbill_3m."""
    px = panel["nasdaq100"]
    ma = px.rolling(TREND_MA_MONTHS, min_periods=TREND_MA_MONTHS).mean()
    spread = panel["gs10"] - panel["tbill_3m"]
    rv = ndx_rvol.reindex(panel.index)
    return pd.DataFrame(
        {
            "trend": (px > ma).astype(float).where(ma.notna() & px.notna()),
            "fci": (fci < FCI_UPPER).astype(float).where(fci.notna()),
            "curve": (spread > 0).astype(float).where(spread.notna()),
            "volscale": (VOL_TARGET / rv).clip(upper=1.0).where(rv.notna() & (rv > 0)),
            "realised_vol": rv,
            "curve_spread": spread,
        },
        index=panel.index,
    )


def round_step(x: pd.Series, step: float = EXPOSURE_STEP) -> pd.Series:
    return (np.round(x / step) * step).clip(0, 1)


# ---------------------------------------------------------------- suites
def suite_exposures(V: pd.DataFrame) -> pd.DataFrame:
    """Exposure to QQQ for each suite (NaN until all inputs exist)."""
    one = pd.Series(1.0, index=V.index)
    v1 = round_step((V["fci"] + V["trend"] + V["curve"]) / 3 * V["volscale"])
    out = pd.DataFrame(
        {
            "live": V["fci"] * V["trend"],
            "suite_v1": v1,
            "trend_only": V["trend"],
            "buy_hold": one,
        }
    )
    out["suite_v1_core50"] = round_step(CORE_FLOOR_DISPLAY + (1 - CORE_FLOOR_DISPLAY) * out["suite_v1"])
    return out


SUITE_LABELS = {
    "live": "Live rule: FCI AND trend",
    "suite_v1": "Suite v1 (shadow): mean(FCI, trend, curve) x vol scaler",
    "suite_v1_core50": "Suite v1 with a 50% core",
    "trend_only": "Trend only",
    "buy_hold": "Buy & hold",
}

# ---------------------------------------------------------------- shadow log
LOG_COLUMNS = ["signal_month", "logged_on", "trend", "fci", "curve", "volscale", "realised_vol",
               "fci_level", "curve_spread", "ndx_close", "live", "suite_v1", "suite_v1_core50", "trend_only"]


def append_shadow_log(path: Path, V: pd.DataFrame, E: pd.DataFrame, fci: pd.Series, px: pd.Series,
                      logged_on: pd.Timestamp) -> pd.DataFrame:
    """Append rows for signal months newer than the last logged month. Existing rows
    are never modified. Returns the full log."""
    path = Path(path)
    if path.exists():
        log = pd.read_csv(path, dtype={"signal_month": str, "logged_on": str})
    else:
        log = pd.DataFrame(columns=LOG_COLUMNS)
    ready = V[["trend", "fci", "curve", "volscale"]].notna().all(axis=1) & E["suite_v1"].notna()
    months = V.index[ready]
    if len(months) == 0:
        return log
    if len(log):
        last_logged = pd.Period(log["signal_month"].iloc[-1], "M")
        new = [m for m in months if m.to_period("M") > last_logged]
    else:
        new = [months[-1]]  # inception: start the forward record at the latest month
    rows = []
    for m in new:
        rows.append({
            "signal_month": m.strftime("%Y-%m"), "logged_on": logged_on.strftime("%Y-%m-%d"),
            "trend": V.at[m, "trend"], "fci": V.at[m, "fci"], "curve": V.at[m, "curve"],
            "volscale": round(float(V.at[m, "volscale"]), 4), "realised_vol": round(float(V.at[m, "realised_vol"]), 4),
            "fci_level": round(float(fci.get(m, np.nan)), 4), "curve_spread": round(float(V.at[m, "curve_spread"]), 4),
            "ndx_close": round(float(px.get(m, np.nan)), 2),
            **{k: round(float(E.at[m, k]), 4) for k in ["live", "suite_v1", "suite_v1_core50", "trend_only"]},
        })
    if rows:
        log = pd.concat([log, pd.DataFrame(rows, columns=LOG_COLUMNS)], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        log.to_csv(path, index=False)
    return log


def shadow_performance(log: pd.DataFrame, ndx_ret: pd.Series, cash_ret: pd.Series) -> pd.DataFrame:
    """Realised return of each logged exposure, held over the month after the signal."""
    if log.empty:
        return pd.DataFrame()
    rows = []
    for _, r in log.iterrows():
        nxt = (pd.Period(r["signal_month"], "M") + 1).to_timestamp()
        if nxt not in ndx_ret.index or pd.isna(ndx_ret.get(nxt)) or pd.isna(cash_ret.get(nxt)):
            continue
        a, c = float(ndx_ret[nxt]), float(cash_ret[nxt])
        row = {"held_month": nxt.strftime("%Y-%m"), "ndx_return": a}
        for k in ["live", "suite_v1", "suite_v1_core50", "trend_only"]:
            e = float(r[k])
            row[k] = e * a + (1 - e) * c
        row["buy_hold"] = a
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- backtest of suites
def suite_backtest(E: pd.DataFrame, ndx_ret: pd.Series, cash_ret: pd.Series, mask: pd.Series, cost: float):
    from .backtest import calc_metrics, run_overlay

    rows = {}
    for k, label in SUITE_LABELS.items():
        res = run_overlay(E[k], ndx_ret, cash_ret, cost=0 if k == "buy_hold" else cost)
        m = mask & res["ret"].notna()
        rows[label] = calc_metrics(res["ret"][m], cash_ret[m], res["position"][m])
    return pd.DataFrame(rows).T
