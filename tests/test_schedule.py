import pandas as pd

from insights.schedule import is_build_day, nth_trading_day


def test_third_trading_day_examples():
    assert nth_trading_day(2027, 1) == pd.Timestamp("2027-01-06")   # Jan 1 Fri holiday, weekend
    assert nth_trading_day(2026, 4) == pd.Timestamp("2026-04-06")   # Good Friday Apr 3
    assert nth_trading_day(2026, 9) == pd.Timestamp("2026-09-03")   # Sep 1 is a Tuesday
    assert nth_trading_day(2025, 9) == pd.Timestamp("2025-09-04")   # Labor Day Mon Sep 1
    assert nth_trading_day(2026, 12) == pd.Timestamp("2026-12-03")


def test_exactly_one_build_day_in_days_1_to_7_every_month():
    for m in pd.date_range("2025-01-01", "2035-12-01", freq="MS"):
        days = [m + pd.Timedelta(days=i) for i in range(7)]
        assert sum(is_build_day(d) for d in days) == 1, m
