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


def test_all_private_wage_preferred_where_available():
    raw = synthetic_raw()
    raw["cpi"] = 200 * 1.002 ** np.arange(len(raw))
    raw["wage_nominal"] = 20 * 1.01 ** np.arange(len(raw))  # production wages: real rising
    allw = 25 * 0.99 ** np.arange(len(raw))  # all private: real falling
    raw["wage_all"] = pd.Series(allw, index=raw.index).where(raw.index >= raw.index[30])
    _, flags, _, _ = build_paulsen_fci(raw)
    rw = flags["real_wage_lower"]
    # the all-private series needs 12 months (+1 release lag) before it takes over
    assert rw[: raw.index[42]].dropna().eq(0).all()
    assert rw[raw.index[43]:].eq(1).all()


def test_pre_history_proxies_fill_only_where_primary_missing():
    raw = synthetic_raw()
    raw["1y_trsy"] = 2 + np.arange(len(raw)) * 0.05  # always rising
    raw["fed_deficit_nipa"] = -1000 + np.arange(len(raw)) * 10.0  # deficit always shrinking
    raw.loc[: raw.index[29], ["2y_trsy", "fed_deficit"]] = np.nan
    _, flags, _, _ = build_paulsen_fci(raw)
    early = raw.index[20]  # after the 4-month NIPA release lag and 12-month change
    assert flags.loc[early, "2y_yield_higher"] == 1
    assert flags.loc[early, "fiscal_juice_smaller"] == 1
    # once the primary 2y has 12 months of history it decides, not the proxy
    late = raw.index[45]
    expected = float(raw["2y_trsy"].diff(12)[late] > 0)
    assert flags.loc[late, "2y_yield_higher"] == expected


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


# ---------- charts ----------

def test_forward_max_drawdown_and_episodes():
    from insights.charts import drawdown_episodes, forward_max_drawdown
    px = pd.Series([100, 110, 90, 80, 120, 130, 100, 140], index=months(8), dtype=float)
    f = forward_max_drawdown(px, horizon=2)
    assert f.iloc[0] == pytest.approx(90 / 100 - 1)       # worst of t+1..t+2
    assert f.iloc[1] == pytest.approx(80 / 110 - 1)
    assert f.iloc[-2:].isna().all()                        # no full window: not scored
    eps = drawdown_episodes(px, depth=-0.20, merge_gap=1)
    assert len(eps) == 2                                   # 110 -> 80 (-27%), then 130 -> 100 (-23%)
    assert eps.iloc[0].peak == px.index[1] and eps.iloc[0].depth == pytest.approx(80 / 110 - 1)
    assert eps.iloc[1].peak == px.index[5] and eps.iloc[1].trough == px.index[6]
    # a second crash inside a long bear market (never back to the old high) still counts
    bear = pd.Series([100, 50, 60, 70, 75, 50, 55], index=months(7), dtype=float)
    assert len(drawdown_episodes(bear, depth=-0.20, window=3, merge_gap=0)) == 2


def test_charts_render_on_synthetic_data(tmp_path, monkeypatch):
    import insights.charts as charts
    from insights.votes import compute_votes, suite_exposures
    monkeypatch.setattr(charts, "ASSET_DIR", tmp_path)
    raw = synthetic_raw(n=180)
    raw["gs10"] = raw["10y_trsy"]
    df, _, _, fci = build_paulsen_fci(raw)
    panel = build_strategy_panel(df, fci)
    rvol = pd.Series(np.linspace(0.1, 0.4, len(df)), index=df.index)
    V = compute_votes(df, fci, rvol)
    E = suite_exposures(V)
    R = charts.strategy_returns(panel, E)
    assert list(R.columns) == ["buy_hold", "trend"]  # suite_v2 needs real-rate / NFCI inputs
    charts.plot_recent(panel); charts.plot_fci_vs_nasdaq(panel); charts.plot_equity(R); charts.plot_drawdown(R)
    charts.plot_exposure_history(E); charts.plot_vote_heatmap(V, E)
    stats, base, cov = charts.vote_track_record(panel, V, E)
    charts.plot_vote_track_record(stats, base, cov)
    perf = pd.DataFrame({"held_month": ["2026-01", "2026-02"], **{k: [0.01, -0.02] for k in
                         ["buy_hold", "trend_only", "suite_v2"]}})
    assert charts.plot_shadow_performance(perf) and not charts.plot_shadow_performance(perf.iloc[:1])
    assert {"recent.png", "fci_vs_nasdaq.png", "strategy_equity_curve.png", "drawdown.png", "exposure_history.png",
            "vote_heatmap.png", "vote_track_record.png", "shadow_performance.png"} <= {p.name for p in tmp_path.iterdir()}


def test_fetch_series_retries_then_falls_back(monkeypatch):
    from insights import data
    calls = {"api": 0, "csv": 0}

    def api(code, start, key):
        calls["api"] += 1
        raise ValueError(None)

    def csv(code, start):
        calls["csv"] += 1
        if calls["csv"] < 2:
            raise OSError("502")
        return pd.Series([1.0, 2.0], index=pd.to_datetime(["2020-01-01", "2020-02-01"]))

    monkeypatch.setenv("FRED_API_KEY", "dummy")
    monkeypatch.setattr(data, "_fetch_fredapi", api)
    monkeypatch.setattr(data, "_fetch_fredgraph", csv)
    s = data.fetch_series("X", "2020-01-01", attempts=3, sleep=lambda t: None)
    assert calls == {"api": 3, "csv": 2} and s.tolist() == [1.0, 2.0]
