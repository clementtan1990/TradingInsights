"""Monthly NDX/T-bill overlay backtests."""
import numpy as np
import pandas as pd

from .config import COST_PER_TURNOVER, FCI_UPPER, TREND_MA_MONTHS

STRATEGIES = {
    "buy_hold": "Buy & Hold Nasdaq 100",
    "trend": "10MMA only",
    "fci": f"FCI < {FCI_UPPER} only",
    "fci_trend": "FCI + 10MMA (current model)",
}


def run_overlay(signal: pd.Series, asset_ret: pd.Series, cash_ret: pd.Series,
                cost: float = COST_PER_TURNOVER) -> pd.DataFrame:
    """Signal (0..1) known at month-end t sets the position held in t+1.

    The unused part of the position earns T-bills. Cost is charged on each
    change in position.
    """
    position = signal.shift(1)
    turnover = position.diff().abs()  # NaN in the first live month: no entry cost
    ret = position * asset_ret + (1 - position) * cash_ret - cost * turnover.fillna(0)
    return pd.DataFrame({"position": position, "ret": ret.where(position.notna())})


def build_strategy_panel(df: pd.DataFrame, indicator: pd.Series) -> pd.DataFrame:
    panel = pd.DataFrame(
        {
            "fci": indicator,
            "nasdaq100": df["nasdaq100"],
            "recessions": df["recessions"],
            "tbill_3m": df["tbill_3m"],
        }
    )
    panel["ndx_ret"] = panel["nasdaq100"].pct_change(fill_method=None)
    panel["cash_ret"] = panel["tbill_3m"] / 100 / 12

    panel["ndx_10mma"] = panel["nasdaq100"].rolling(TREND_MA_MONTHS, min_periods=TREND_MA_MONTHS).mean()
    valid_trend = panel["ndx_10mma"].notna()
    valid_fci = panel["fci"].notna()
    # 1.0 / 0.0, NaN while the input is not available yet
    panel["trend_ok"] = (panel["nasdaq100"] > panel["ndx_10mma"]).astype(float).where(valid_trend)
    panel["fci_ok"] = (panel["fci"] < FCI_UPPER).astype(float).where(valid_fci)

    signals = {
        "buy_hold": pd.Series(1.0, index=panel.index).where(panel["nasdaq100"].notna()),
        "trend": panel["trend_ok"],
        "fci": panel["fci_ok"],
        "fci_trend": panel["fci_ok"] * panel["trend_ok"],
    }
    for key, sig in signals.items():
        res = run_overlay(sig, panel["ndx_ret"], panel["cash_ret"], cost=0 if key == "buy_hold" else COST_PER_TURNOVER)
        panel[f"{key}_signal"] = sig
        panel[f"{key}_position"] = res["position"]
        panel[f"{key}_ret"] = res["ret"]

    # Compare all strategies on the months where every one is live.
    common = panel[[f"{k}_ret" for k in STRATEGIES]].notna().all(axis=1) & panel["cash_ret"].notna()
    panel["in_sample"] = common
    for key in STRATEGIES:
        r = panel[f"{key}_ret"].where(common)
        eq = (1 + r.fillna(0)).cumprod().where(common.cummax())
        panel[f"{key}_equity"] = eq
        panel[f"{key}_dd"] = eq / eq.cummax() - 1

    # Backward-compatible column names
    panel["raw_signal"] = panel["fci_trend_signal"]
    panel["position"] = panel["fci_trend_position"]
    panel["strategy_ret"] = panel["fci_trend_ret"]
    return panel


def calc_metrics(ret: pd.Series, cash_ret: pd.Series, position: pd.Series) -> dict:
    data = pd.concat({"ret": ret, "cash": cash_ret, "pos": position}, axis=1).dropna()
    if data.empty:
        return {}
    years = len(data) / 12
    equity = (1 + data["ret"]).cumprod()
    excess = data["ret"] - data["cash"]
    vol = data["ret"].std() * np.sqrt(12)
    return {
        "months": len(data),
        "total_return": equity.iloc[-1] - 1,
        "cagr": equity.iloc[-1] ** (1 / years) - 1,
        "vol": vol,
        "sharpe": excess.mean() * 12 / vol if vol > 0 else np.nan,
        "max_drawdown": (equity / equity.cummax() - 1).min(),
        "time_in_market": data["pos"].mean(),
        "switches": int((data["pos"].diff().abs() > 0).sum()),
    }


def metrics_table(panel: pd.DataFrame) -> pd.DataFrame:
    sample = panel[panel["in_sample"]]
    rows = {
        label: calc_metrics(sample[f"{key}_ret"], sample["cash_ret"], sample[f"{key}_position"])
        for key, label in STRATEGIES.items()
    }
    return pd.DataFrame(rows).T
