import numpy as np
import pandas as pd
import pytest

import insights.vwra as vw


def daily(n_months=30, seed=0, start="2022-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n_months * 21)
    return pd.Series(100 * np.exp(rng.normal(0.0003, 0.01, len(idx)).cumsum()), index=idx)


def fred(idx):
    return pd.DataFrame({"gs10": 4.0, "tbill_3m": 3.0}, index=idx)


def test_compute_votes_and_exposures():
    d = daily()
    today = d.index[-1] + pd.offsets.MonthBegin(1)  # every month in d is complete
    months = pd.date_range("2022-01-01", periods=30, freq="MS")
    fci = pd.Series(5.0, index=months)
    V, E = vw.compute(d, fred(months), fci, today)
    m = V["trend"].dropna().index[-1]
    assert V.at[m, "trend"] == float(V.at[m, "acwi"] > V.at[m, "acwi_10mma"])
    assert V["trend"].iloc[:9].isna().all()                     # needs 10 months
    assert E.at[m, "live"] == V.at[m, "trend"]
    assert E.at[m, "live_core50"] == pytest.approx(0.5 + 0.5 * V.at[m, "trend"])
    assert E["suite_v1"].dropna().between(0, 1).all()
    assert ((E["suite_v1"].dropna() * 10).round(6) % 1 == 0).all()  # 10% steps


def test_partial_month_is_not_a_signal():
    d = daily()
    today = d.index[-1]  # the last month is still running
    months = pd.date_range("2022-01-01", periods=30, freq="MS")
    V, _ = vw.compute(d, fred(months), pd.Series(5.0, index=months), today)
    assert V.index[-1] < today.to_period("M").to_timestamp()


def test_vwra_log_is_append_only(tmp_path):
    months = pd.date_range("2022-01-01", periods=30, freq="MS")
    d = daily()
    V, E = vw.compute(d, fred(months), pd.Series(5.0, index=months), d.index[-1] + pd.offsets.MonthBegin(1))
    p = tmp_path / "log.csv"
    log1 = vw.append_log(p, V.iloc[:-1], E.iloc[:-1], pd.Timestamp("2024-06-20"))
    assert len(log1) == 1
    before = p.read_bytes()
    log2 = vw.append_log(p, V, E, pd.Timestamp("2024-07-20"))
    assert len(log2) == 2 and p.read_bytes().startswith(before)
    vw.append_log(p, V, E, pd.Timestamp("2024-07-21"))           # same data again: nothing added
    assert len(pd.read_csv(p)) == 2


def test_forward_performance_uses_next_month():
    log = pd.DataFrame({"signal_month": ["2026-10"], "live": [0.0], "live_core50": [0.5], "suite_v1": [0.3]})
    idx = pd.date_range("2026-10-01", periods=2, freq="MS")
    a, c = pd.Series([0.05, -0.10], index=idx), pd.Series([0.003, 0.003], index=idx)
    p = vw.forward_performance(log, a, c).iloc[0]
    assert p["held_month"] == "2026-11"
    assert p["live"] == pytest.approx(0.003) and p["buy_hold"] == pytest.approx(-0.10)
    assert p["live_core50"] == pytest.approx(0.5 * -0.10 + 0.5 * 0.003)


def test_download_failure_writes_notice_page(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "OUTPUT_DIR", tmp_path)
    def boom(*a, **k):
        raise OSError("blocked")
    assert vw.build(pd.DataFrame(), pd.Series(dtype=float), pd.Timestamp("2026-12-20"), fetch=boom) is None
    assert "Data Unavailable" in (tmp_path / "vwra.html").read_text()
