"""Paulsen 8-component Financial Conditions count, point-in-time."""
import pandas as pd

from .config import RELEASE_LAG_MONTHS

FLAG_NAMES = [
    "10y_yield_higher",
    "2y_yield_higher",
    "curve_flatter",
    "fiscal_juice_smaller",
    "real_m2_growth_lower",
    "oil_higher",
    "cpi_inflation_higher",
    "real_wage_lower",
]


def apply_release_lags(raw: pd.DataFrame, lags: dict = RELEASE_LAG_MONTHS) -> pd.DataFrame:
    """Shift each input so month t holds only what was public at the end of t."""
    df = raw.copy()
    for col, lag in lags.items():
        if col in df and lag:
            df[col] = df[col].shift(lag)
    return df


def build_paulsen_fci(raw: pd.DataFrame, lags: dict = RELEASE_LAG_MONTHS):
    """
    Each component counts 1 when restrictive:
    1. 10y yield higher than 12m ago
    2. 2y yield higher than 12m ago
    3. 10y-2y curve flatter than 12m ago
    4. TTM federal deficit smaller than 12m ago (less fiscal juice)
    5. annual real M2 growth lower than 12m ago
    6. oil price higher than 12m ago
    7. annual CPI inflation higher than 12m ago
    8. real wage (nominal hourly earnings / CPI) lower than 12m ago

    This follows Paulsen, "A New 'Leading' U.S. Financial Conditions Gauge" (Sep 2026);
    see research/notes/2026-12-23-fci-methodology-match.md. Wages are all private
    employees (CES0500000003) where available, else production workers (AHETPI).
    Before the primary series exist, the 1y yield stands in for the 2y (pre-1976) and
    the NIPA federal deficit for the Treasury one (pre-1981), so the count runs from 1970.

    Inputs are release-lagged first. Returns (transformed, flags, count, 3m avg).
    """
    df = apply_release_lags(raw, lags)

    def col(name):
        return df[name] if name in df else pd.Series(float("nan"), index=df.index)

    def spliced(primary: pd.Series, proxy: pd.Series) -> pd.Series:
        """12-month change from the primary series, the proxy's where the primary has none."""
        return primary.combine_first(proxy)

    df["yc_10y_2y"] = df["10y_trsy"] - df["2y_trsy"]
    # MTSDS133FMS: deficits are negative, so a shrinking deficit is a rise.
    df["fed_deficit_ttm"] = df["fed_deficit"].rolling(12, min_periods=12).sum()
    df["real_m2_yoy"] = df["real_m2"].pct_change(12, fill_method=None)
    df["cpi_yoy"] = df["cpi"].pct_change(12, fill_method=None)
    # Hourly earnings are nominal dollars; deflate to get the real wage.
    df["real_wage_rate"] = df["wage_nominal"] / df["cpi"]
    df["real_wage_all"] = col("wage_all") / df["cpi"]

    changes = {
        "10y_yield_higher": (df["10y_trsy"].diff(12), 1),
        "2y_yield_higher": (spliced(df["2y_trsy"].diff(12), col("1y_trsy").diff(12)), 1),
        "curve_flatter": (spliced(df["yc_10y_2y"].diff(12), (df["10y_trsy"] - col("1y_trsy")).diff(12)), -1),
        # FGDEF is negative in deficit too (SAAR, so already an annual rate).
        "fiscal_juice_smaller": (spliced(df["fed_deficit_ttm"].diff(12), col("fed_deficit_nipa").diff(12)), 1),
        "real_m2_growth_lower": (df["real_m2_yoy"].diff(12), -1),
        "oil_higher": (df["oil"].diff(12), 1),
        "cpi_inflation_higher": (df["cpi_yoy"].diff(12), 1),
        "real_wage_lower": (spliced(df["real_wage_all"].pct_change(12, fill_method=None),
                                    df["real_wage_rate"].pct_change(12, fill_method=None)), -1),
    }

    flags = pd.DataFrame(index=df.index)
    for name, (chg, sign) in changes.items():
        flags[name] = ((chg * sign) > 0).astype(float).where(chg.notna())

    count = flags.sum(axis=1, min_count=len(FLAG_NAMES))
    indicator = count.rolling(3, min_periods=3).mean()
    return df, flags, count, indicator
