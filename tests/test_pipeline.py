import numpy as np
import pandas as pd
import pytest

from insights.backtest import build_strategy_panel, calc_metrics, run_overlay
from insights.data import build_monthly_panel, ffill_within, to_month_end
from insights.signals import build_paulsen_fci


def months(n, start="2000-01-01"):
    return pd.date_range(start, periods=n, freq="MS")


def synthetic_raw(n=60, seed=0):
    rng = np.random.default_rng(seed)
    idx = months(n)
    walk = lambda scale: pd.Series(rng.normal(0, scale, n).cumsum(), index=idx)
    return pd.DataFrame(
        {
            "10y_trsy": 4 + walk(0.2),
            "2y_trsy": 3 + walk(0.2),
            "fed_deficit": -100 + walk(10),
            "real_m2": 5000 * np.exp(walk(0.005)),
            "oil": 60 + walk(2),
            "cpi": 200 * np.exp(walk(0.002) + np.arange(n) * 0.002),
            "wage_nominal": 20 * np.exp(walk(0.003) + np.arange(n) * 0.003),
            "recessions": 0.0,
            "nasdaq100": 1000 * np.exp(walk(0.05)),
            "tbill_3m": 3.0,
        },
        index=idx,
    )


# ---------- data hygiene ----------

def test_partial_current_month_is_dropped():
    daily = pd.Series(1.0, index=pd.date_range("2026-09-01", "2026-11-19", freq="B"))
    m = to_month_end(daily, today=pd.Timestamp("2026-11-20"))
    assert m.index.max() == pd.Timestamp("2026-10-01")


def test_no_forward_fill_past_last_observation():
    s = pd.Series([1.0, np.nan, 3.0, np.nan, np.nan], index=months(5))
    out = ffill_within(s)
    assert out.iloc[1] == 1.0  # gap inside history is filled
    assert out.iloc[3:].isna().all()  # nothing invented after the last value


def test_monthly_panel_has_no_duplicated_latest_month():
    today = pd.Timestamp("2026-11-20")
    daily = pd.Series(np.arange(60.0), index=pd.date_range("2026-09-01", periods=60, freq="B"))
    monthly_series = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-09-01", "2026-10-01"]))
    panel, last_obs = build_monthly_panel({"px": daily, "cpi": monthly_series}, today)
    assert panel.index.max() == pd.Timestamp("2026-10-01")
    assert not (panel.iloc[-1] == panel.iloc[-2]).all()


# ---------- point-in-time signals ----------

def test_cpi_change_affects_signal_no_earlier_than_release_lag():
    raw = synthetic_raw()
    _, flags_a, _, _ = build_paulsen_fci(raw)
    shocked = raw.copy()
    t = raw.index[40]
    shocked.loc[t:, "cpi"] *= 1.10  # CPI jump observed for month t
    _, flags_b, _, _ = build_paulsen_fci(shocked)
    diff = (flags_a.fillna(-1) != flags_b.fillna(-1)).any(axis=1)
    first_change = diff[diff].index.min()
    assert first_change >= raw.index[41]  # CPI lag = 1 month


def test_real_wage_component_uses_deflated_wage():
    raw = synthetic_raw()
    raw["wage_nominal"] = 20 * 1.001 ** np.arange(len(raw))  # nominal always rising
    raw["cpi"] = 200 * 1.01 ** np.arange(len(raw))  # CPI rising faster
    _, flags, _, _ = build_paulsen_fci(raw)
    assert flags["real_wage_lower"].dropna().eq(1).all()


# ---------- backtest ----------

def test_position_is_signal_shifted_one_month():
    idx = months(4)
    sig = pd.Series([1.0, 0.0, 1.0, 1.0], index=idx)
    asset = pd.Series([0.0, 0.10, -0.10, 0.05], index=idx)
    cash = pd.Series(0.01, index=idx)
    res = run_overlay(sig, asset, cash, cost=0.0)
    assert np.isnan(res["position"].iloc[0])
    assert res["position"].tolist()[1:] == [1.0, 0.0, 1.0]
    assert res["ret"].iloc[1] == pytest.approx(0.10)  # invested
    assert res["ret"].iloc[2] == pytest.approx(0.01)  # in cash, earns T-bill


def test_costs_charged_on_switches_only():
    idx = months(5)
    sig = pd.Series([1.0, 1.0, 0.0, 0.0, 1.0], index=idx)
    zero = pd.Series(0.0, index=idx)
    res = run_overlay(sig, zero, zero, cost=0.001)
    assert res["ret"].tolist()[1:] == pytest.approx([0.0, 0.0, -0.001, 0.0])


def test_metrics_on_constant_returns():
    idx = months(24)
    r = pd.Series(0.01, index=idx)
    m = calc_metrics(r, pd.Series(0.0, index=idx), pd.Series(1.0, index=idx))
    assert m["cagr"] == pytest.approx(1.01 ** 12 - 1)
    assert m["max_drawdown"] == 0
    assert m["switches"] == 0


def test_strategy_panel_end_to_end():
    raw = synthetic_raw(n=80)
    df, _, _, fci = build_paulsen_fci(raw)
    panel = build_strategy_panel(df, fci)
    for key in ["buy_hold", "trend", "fci", "fci_trend"]:
        assert panel.loc[panel["in_sample"], f"{key}_ret"].notna().all()
    assert panel["in_sample"].sum() > 30
