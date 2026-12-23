"""Download FRED series and turn them into a clean month-end panel.

Rules:
- A month is kept only once it has ended (no partial current month).
- A series is never forward-filled past its own last real observation.
"""
import io
import os
import time
import urllib.request

import numpy as np
import pandas as pd

FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd={start}"


def _fetch_fredapi(code: str, start: str, api_key: str) -> pd.Series:
    from fredapi import Fred

    return Fred(api_key=api_key).get_series(code, observation_start=start)


def _fetch_fredgraph(code: str, start: str) -> pd.Series:
    """Keyless CSV download, used when FRED_API_KEY is not set."""
    with urllib.request.urlopen(FREDGRAPH_URL.format(code=code, start=start), timeout=60) as r:
        df = pd.read_csv(io.BytesIO(r.read()), index_col=0, parse_dates=True, na_values=".")
    return df.iloc[:, 0]


def fetch_series(code: str, start: str, attempts: int = 4, wait: float = 10.0, sleep=time.sleep) -> pd.Series:
    """Download one series. FRED sometimes returns temporary errors (502 / 503), so each source is
    retried with growing waits, and the keyless CSV is tried if the API keeps failing."""
    api_key = os.getenv("FRED_API_KEY")
    sources = ([lambda: _fetch_fredapi(code, start, api_key)] if api_key else []) + [lambda: _fetch_fredgraph(code, start)]
    last = None
    for fetch in sources:
        for i in range(attempts):
            try:
                return pd.to_numeric(fetch(), errors="coerce").dropna()
            except Exception as e:  # network errors, HTTP 5xx, fredapi's ValueError
                last = e
                if i < attempts - 1:
                    sleep(wait * (i + 1))
    raise RuntimeError(f"FRED download failed for {code}") from last


def to_month_end(s: pd.Series, today: pd.Timestamp) -> pd.Series:
    """Last observation in each calendar month, labelled by month start.

    Months that have not ended as of `today` are dropped, so a partial month
    never appears as data.
    """
    s = s.dropna().sort_index()
    m = s.groupby(s.index.to_period("M")).last()
    m = m[m.index < today.to_period("M")]
    m.index = m.index.to_timestamp()  # month start, matching the earlier CSVs
    return m


def ffill_within(s: pd.Series) -> pd.Series:
    """Forward-fill gaps inside a series' history, never past its last value."""
    last = s.last_valid_index()
    if last is None:
        return s
    return s.ffill().where(s.index <= last)


def apply_publication_delay(series: dict, delays: dict) -> dict:
    """Re-date each observation to the day it was published (e.g. weekly NFCI: Friday + 5 days),
    so month-end sampling only sees what was public by then."""
    out = dict(series)
    for name, days in delays.items():
        if name in out and days:
            s = out[name].copy()
            s.index = s.index + pd.Timedelta(days=days)
            out[name] = s
    return out


def build_monthly_panel(series: dict, today: pd.Timestamp):
    """series: name -> raw native-frequency Series.

    Returns (monthly panel, table of last real observation date per series).
    """
    monthly = {name: to_month_end(s, today) for name, s in series.items()}
    panel = pd.concat(monthly, axis=1).sort_index()
    panel = panel.apply(ffill_within)

    last_obs = pd.DataFrame(
        {
            "last_observation": {n: s.dropna().index.max() for n, s in series.items()},
            "last_complete_month": {n: m.last_valid_index() for n, m in monthly.items()},
        }
    )
    return panel, last_obs


def realised_vol_monthly(daily: pd.Series, today: pd.Timestamp) -> pd.Series:
    """Annualised volatility of daily log returns within each complete month."""
    s = daily.dropna().sort_index()
    lr = np.log(s).diff().dropna()
    rv = lr.groupby(lr.index.to_period("M")).std() * np.sqrt(252)
    rv = rv[rv.index < today.to_period("M")]
    rv.index = rv.index.to_timestamp()
    return rv


def load_raw_series(mapping: dict, start: str) -> dict:
    series = {}
    for name, code in mapping.items():
        print(f"Downloading {name}: {code}")
        series[name] = fetch_series(code, start)
    return series


def load_raw_data(mapping: dict, start: str, today: pd.Timestamp | None = None):
    today = pd.Timestamp.today().normalize() if today is None else today
    return build_monthly_panel(load_raw_series(mapping, start), today)
