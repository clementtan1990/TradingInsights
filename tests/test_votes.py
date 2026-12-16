import numpy as np
import pandas as pd
import pytest

from insights.data import realised_vol_monthly
from insights.votes import (append_shadow_log, compute_votes, round_step, shadow_performance,
                            suite_exposures)


def months(n, start="2020-01-01"):
    return pd.date_range(start, periods=n, freq="MS")


def make_inputs(n=24, seed=0):
    rng = np.random.default_rng(seed)
    idx = months(n)
    panel = pd.DataFrame({
        "nasdaq100": 100 * np.exp(rng.normal(0.01, 0.05, n).cumsum()),
        "gs10": 4.0 + rng.normal(0, 0.3, n),
        "tbill_3m": 4.0 + rng.normal(0, 0.3, n),
    }, index=idx)
    fci = pd.Series(rng.integers(3, 8, n).astype(float), index=idx)
    rvol = pd.Series(rng.uniform(0.1, 0.5, n), index=idx)
    return panel, fci, rvol


def test_vote_definitions():
    panel, fci, rvol = make_inputs()
    V = compute_votes(panel, fci, rvol)
    t = panel.index[15]
    ma = panel["nasdaq100"].rolling(10).mean()[t]
    assert V.at[t, "trend"] == float(panel.at[t, "nasdaq100"] > ma)
    assert V.at[t, "fci"] == float(fci[t] < 6)
    assert V.at[t, "curve"] == float(panel.at[t, "gs10"] - panel.at[t, "tbill_3m"] > 0)
    assert V.at[t, "volscale"] == pytest.approx(min(1.0, 0.2 / rvol[t]))
    assert V["volscale"].max() <= 1.0
    assert V["trend"].iloc[:9].isna().all()  # no trend vote before 10 months of data


def test_votes_are_point_in_time():
    panel, fci, rvol = make_inputs()
    V1 = compute_votes(panel, fci, rvol)
    p2 = panel.copy(); p2.iloc[-1] *= 3  # change only the last month
    r2 = rvol.copy(); r2.iloc[-1] = 0.9
    V2 = compute_votes(p2, fci, r2)
    pd.testing.assert_frame_equal(V1.iloc[:-1], V2.iloc[:-1])


def test_suite_exposures_and_rounding():
    idx = months(3)
    V = pd.DataFrame({"trend": [1.0, 0.0, 1.0], "fci": [1.0, 0.0, 0.0], "curve": [1.0, 1.0, 1.0],
                      "volscale": [1.0, 0.42, 0.5], "realised_vol": [0.1, 0.48, 0.4], "curve_spread": [1, 1, 1]}, index=idx)
    E = suite_exposures(V)
    assert E["live"].tolist() == [1.0, 0.0, 0.0]
    assert E["suite_v1"].tolist() == pytest.approx([1.0, 0.1, 0.3])  # 1, 1/3*0.42=0.14->0.1, 2/3*0.5=0.33->0.3
    assert E["suite_v1_core50"].tolist() == pytest.approx([1.0, 0.6, 0.6])  # 0.5+0.5*0.1=0.55->0.6, 0.65->0.6
    assert round_step(pd.Series([0.04, 0.05, 1.3])).tolist() == pytest.approx([0.0, 0.0, 1.0])


def test_shadow_log_is_append_only(tmp_path):
    panel, fci, rvol = make_inputs()
    path = tmp_path / "shadow_log.csv"
    V = compute_votes(panel, fci, rvol); E = suite_exposures(V)
    log1 = append_shadow_log(path, V.iloc[:-2], E.iloc[:-2], fci, panel["nasdaq100"], pd.Timestamp("2021-11-20"))
    assert len(log1) == 1  # inception logs only the latest ready month
    first = pd.read_csv(path, dtype=str)

    # data revised for past months + two new months
    p2 = panel.copy(); p2.iloc[:-2] *= 0.5
    f2 = fci.copy(); f2[:] = 9.0
    V2 = compute_votes(p2, f2, rvol); E2 = suite_exposures(V2)
    log2 = append_shadow_log(path, V2, E2, f2, p2["nasdaq100"], pd.Timestamp("2022-01-20"))
    assert len(log2) == 3
    after = pd.read_csv(path, dtype=str)
    pd.testing.assert_frame_equal(after.iloc[:1], first)  # the logged row is unchanged despite revisions
    assert after["signal_month"].tolist() == sorted(set(after["signal_month"]))  # no duplicates, ordered

    # rerun with no new months: file unchanged
    append_shadow_log(path, V2, E2, f2, p2["nasdaq100"], pd.Timestamp("2022-01-21"))
    pd.testing.assert_frame_equal(pd.read_csv(path, dtype=str), after)


def test_shadow_performance():
    log = pd.DataFrame({"signal_month": ["2026-10"], "live": [0.0], "suite_v1": [0.5], "suite_v1_core50": [0.8], "trend_only": [1.0]})
    idx = pd.to_datetime(["2026-10-01", "2026-11-01"])
    ndx = pd.Series([0.0, -0.10], index=idx); cash = pd.Series([0.0, 0.004], index=idx)
    p = shadow_performance(log, ndx, cash).iloc[0]
    assert p["held_month"] == "2026-11"
    assert p["live"] == pytest.approx(0.004)
    assert p["suite_v1"] == pytest.approx(0.5 * -0.10 + 0.5 * 0.004)
    assert p["trend_only"] == pytest.approx(-0.10)


def test_realised_vol_drops_partial_month():
    d = pd.Series(100 * np.exp(np.random.default_rng(1).normal(0, 0.01, 70).cumsum()),
                  index=pd.bdate_range("2026-09-01", periods=70))
    rv = realised_vol_monthly(d, pd.Timestamp("2026-11-20"))
    assert rv.index.max() == pd.Timestamp("2026-10-01")
