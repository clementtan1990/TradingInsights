"""Indicator votes, suites and the append-only shadow log.

A vote is a monthly Series dated at month-end t, using only data public by the end
of t: 1 = risk-on, 0 = risk-off, NaN while unavailable. A scaler is in [0, 1] and
multiplies exposure. A suite maps votes to a QQQ exposure in [0, 1]; the rest sits
in cash (modelled as T-bills).

Suite v2 is the live rule (owner decision 2026-12-24). It weighs three families equally:
price (trend), policy (FCI, real rate), markets (curve, NFCI), times the vol scaler, in
thirds. The key "live" is the retired rule (FCI AND trend), kept for the record and for the
frozen suite v1 log; it is no longer shown on the dashboard.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import (CORE_FLOOR_DISPLAY, EXPOSURE_STEP, FCI_UPPER, NFCI_MAX, REAL_RATE_MAX, SUITE_V2_STEP,
                     TREND_MA_MONTHS, VOL_TARGET)

# ---------------------------------------------------------------- votes
VOTES = {
    "trend": dict(family="Price", kind="vote", label=f"Nasdaq-100 Above Its {TREND_MA_MONTHS}-Month Average"),
    "fci": dict(family="Policy", kind="vote", label=f"Paulsen FCI (3m Avg) Below {FCI_UPPER}"),
    "real_rate": dict(family="Policy", kind="vote", label=f"Real Policy Rate (Fed Funds - Core CPI) Below {REAL_RATE_MAX:g}%",
                      suite="v2"),
    "curve": dict(family="Markets", kind="vote", label="Yield Curve 10y-3m Positive (GS10 - TB3MS)"),
    "nfci": dict(family="Markets", kind="vote", label="Chicago Fed NFCI Below 0 (Looser Than Average)", suite="v2"),
    "volscale": dict(family="Volatility", kind="scaler", label=f"Vol Scaler: Min(1, {VOL_TARGET:.0%} / Last Month's Realised Vol)"),
}


def _col(panel: pd.DataFrame, name: str) -> pd.Series:
    return panel[name] if name in panel else pd.Series(np.nan, index=panel.index)


def compute_votes(panel: pd.DataFrame, fci: pd.Series, ndx_rvol: pd.Series) -> pd.DataFrame:
    """panel: release-lagged monthly panel with nasdaq100, gs10, tbill_3m."""
    px = panel["nasdaq100"]
    ma = px.rolling(TREND_MA_MONTHS, min_periods=TREND_MA_MONTHS).mean()
    spread = panel["gs10"] - panel["tbill_3m"]
    rv = ndx_rvol.reindex(panel.index)
    # Suite v2 inputs (optional columns; NaN when absent). core_cpi is already release-lagged.
    real_rate = _col(panel, "fed_funds") - _col(panel, "core_cpi").pct_change(12, fill_method=None) * 100
    nfci = _col(panel, "nfci")
    return pd.DataFrame(
        {
            "trend": (px > ma).astype(float).where(ma.notna() & px.notna()),
            "fci": (fci < FCI_UPPER).astype(float).where(fci.notna()),
            "real_rate": (real_rate < REAL_RATE_MAX).astype(float).where(real_rate.notna()),
            "curve": (spread > 0).astype(float).where(spread.notna()),
            "nfci": (nfci < NFCI_MAX).astype(float).where(nfci.notna()),
            "volscale": (VOL_TARGET / rv).clip(upper=1.0).where(rv.notna() & (rv > 0)),
            "realised_vol": rv,
            "curve_spread": spread,
            "real_rate_level": real_rate,
            "nfci_level": nfci,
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
    if {"real_rate", "nfci"} <= set(V.columns):
        families = (V["trend"] + (V["fci"] + V["real_rate"]) / 2 + (V["curve"] + V["nfci"]) / 2) / 3
        out["suite_v2"] = round_step(families * V["volscale"], SUITE_V2_STEP)
    else:
        out["suite_v2"] = np.nan
    return out


SUITE_LABELS = {
    "live": "Retired Rule: FCI AND Trend",
    "suite_v1": "Suite v1 (Shadow): Mean(FCI, Trend, Curve) x Vol Scaler",
    "suite_v1_core50": "Suite v1 With A 50% Core",
    "suite_v2": "Suite v2 (Live): Families (Trend | FCI, Real Rate | Curve, NFCI) x Vol Scaler",
    "trend_only": "Trend Only",
    "buy_hold": "Buy & Hold",
}

# ---------------------------------------------------------------- shadow log
LOG_COLUMNS = ["signal_month", "logged_on", "trend", "fci", "curve", "volscale", "realised_vol",
               "fci_level", "curve_spread", "ndx_close", "live", "suite_v1", "suite_v1_core50", "trend_only"]


def _append_log(path: Path, columns: list, ready: pd.Series, make_row) -> pd.DataFrame:
    """Append rows for ready signal months newer than the last logged month. Existing rows
    are never modified. At inception only the latest ready month is logged."""
    path = Path(path)
    if path.exists():
        log = pd.read_csv(path, dtype={"signal_month": str, "logged_on": str})
    else:
        log = pd.DataFrame(columns=columns)
    months = ready.index[ready]
    if len(months) == 0:
        return log
    if len(log):
        last_logged = pd.Period(log["signal_month"].iloc[-1], "M")
        new = [m for m in months if m.to_period("M") > last_logged]
    else:
        new = [months[-1]]  # inception: start the forward record at the latest month
    if new:
        log = pd.concat([log, pd.DataFrame([make_row(m) for m in new], columns=columns)], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        log.to_csv(path, index=False)
    return log


def append_shadow_log(path: Path, V: pd.DataFrame, E: pd.DataFrame, fci: pd.Series, px: pd.Series,
                      logged_on: pd.Timestamp) -> pd.DataFrame:
    """Suite v1 forward record (docs/data/shadow_log.csv). Returns the full log."""
    ready = V[["trend", "fci", "curve", "volscale"]].notna().all(axis=1) & E["suite_v1"].notna()

    def row(m):
        return {
            "signal_month": m.strftime("%Y-%m"), "logged_on": logged_on.strftime("%Y-%m-%d"),
            "trend": V.at[m, "trend"], "fci": V.at[m, "fci"], "curve": V.at[m, "curve"],
            "volscale": round(float(V.at[m, "volscale"]), 4), "realised_vol": round(float(V.at[m, "realised_vol"]), 4),
            "fci_level": round(float(fci.get(m, np.nan)), 4), "curve_spread": round(float(V.at[m, "curve_spread"]), 4),
            "ndx_close": round(float(px.get(m, np.nan)), 2),
            **{k: round(float(E.at[m, k]), 4) for k in ["live", "suite_v1", "suite_v1_core50", "trend_only"]},
        }
    return _append_log(path, LOG_COLUMNS, ready, row)


LOG_COLUMNS_V2 = ["signal_month", "logged_on", "trend", "fci", "real_rate", "curve", "nfci", "volscale",
                  "realised_vol", "real_rate_level", "nfci_level", "ndx_close", "suite_v2"]


def append_shadow_log_v2(path: Path, V: pd.DataFrame, E: pd.DataFrame, px: pd.Series,
                         logged_on: pd.Timestamp) -> pd.DataFrame:
    """Suite v2 forward record (docs/data/shadow_log_v2.csv), separate so the v1 log's columns
    never change. Returns the full log."""
    if "suite_v2" not in E:
        return pd.DataFrame(columns=LOG_COLUMNS_V2)
    ready = E["suite_v2"].notna()

    def row(m):
        return {
            "signal_month": m.strftime("%Y-%m"), "logged_on": logged_on.strftime("%Y-%m-%d"),
            **{k: V.at[m, k] for k in ["trend", "fci", "real_rate", "curve", "nfci"]},
            "volscale": round(float(V.at[m, "volscale"]), 4), "realised_vol": round(float(V.at[m, "realised_vol"]), 4),
            "real_rate_level": round(float(V.at[m, "real_rate_level"]), 4), "nfci_level": round(float(V.at[m, "nfci_level"]), 4),
            "ndx_close": round(float(px.get(m, np.nan)), 2), "suite_v2": round(float(E.at[m, "suite_v2"]), 4),
        }
    return _append_log(path, LOG_COLUMNS_V2, ready, row)


def shadow_performance(log: pd.DataFrame, ndx_ret: pd.Series, cash_ret: pd.Series,
                       keys=("live", "suite_v1", "suite_v1_core50", "trend_only")) -> pd.DataFrame:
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
        for k in keys:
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
        if k not in E or E[k].isna().all():
            continue
        res = run_overlay(E[k], ndx_ret, cash_ret, cost=0 if k == "buy_hold" else cost)
        m = mask & res["ret"].notna()
        rows[label] = calc_metrics(res["ret"][m], cash_ret[m], res["position"][m])
    return pd.DataFrame(rows).T
