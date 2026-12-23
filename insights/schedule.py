"""When the monthly build runs: the 3rd US trading day of each month.

By then every input for the previous month is published (monthly yield and fed funds averages post on the
1st business day; CPI, M2, oil, wages and the deficit used with a one-month lag came out during the month).
The workflow starts at 01:00 UTC (9am Singapore) on days 1-7; this check lets only one of them build.
At 01:00 UTC the US session of that day has not opened, so the signal uses closes through the 2nd trading
day and can be traded on the 3rd.
"""
from __future__ import annotations

import sys

import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay,
                                    USMartinLutherKingJr, USMemorialDay, USPresidentsDay, USThanksgivingDay,
                                    nearest_workday)
from pandas.tseries.offsets import CustomBusinessDay


class NYSECalendar(AbstractHolidayCalendar):
    """Regular NYSE full-day holidays (close enough for picking a build day)."""
    rules = [
        Holiday("New Year's Day", month=1, day=1, observance=nearest_workday),
        USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay,
        Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
        Holiday("Independence Day", month=7, day=4, observance=nearest_workday),
        USLaborDay, USThanksgivingDay,
        Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]


TRADING_DAY = CustomBusinessDay(calendar=NYSECalendar())


def nth_trading_day(year: int, month: int, n: int = 3) -> pd.Timestamp:
    first = pd.Timestamp(year=year, month=month, day=1)
    d = first if TRADING_DAY.is_on_offset(first) else first + TRADING_DAY
    return d + (n - 1) * TRADING_DAY


def is_build_day(date: pd.Timestamp, n: int = 3) -> bool:
    date = pd.Timestamp(date).normalize()
    return date == nth_trading_day(date.year, date.month, n)


if __name__ == "__main__":
    today = pd.Timestamp(sys.argv[1]) if len(sys.argv) > 1 else pd.Timestamp.now(tz="UTC").tz_localize(None)
    print("true" if is_build_day(today) else "false")
