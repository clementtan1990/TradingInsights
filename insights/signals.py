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
    8. real wage (nominal AHETPI / CPI) lower than 12m ago

    Inputs are release-lagged first. Returns (transformed, flags, count, 3m avg).
    """
    df = apply_release_lags(raw, lags)

    df["yc_10y_2y"] = df["10y_trsy"] - df["2y_trsy"]
    # MTSDS133FMS: deficits are negative, so a shrinking deficit is a rise.
    df["fed_deficit_ttm"] = df["fed_deficit"].rolling(12, min_periods=12).sum()
    df["real_m2_yoy"] = df["real_m2"].pct_change(12, fill_method=None)
    df["cpi_yoy"] = df["cpi"].pct_change(12, fill_method=None)
    # AHETPI is nominal dollars per hour; deflate to get the real wage.
    df["real_wage_rate"] = df["wage_nominal"] / df["cpi"]

    changes = {
        "10y_yield_higher": (df["10y_trsy"].diff(12), 1),
        "2y_yield_higher": (df["2y_trsy"].diff(12), 1),
        "curve_flatter": (df["yc_10y_2y"].diff(12), -1),
        "fiscal_juice_smaller": (df["fed_deficit_ttm"].diff(12), 1),
        "real_m2_growth_lower": (df["real_m2_yoy"].diff(12), -1),
        "oil_higher": (df["oil"].diff(12), 1),
        "cpi_inflation_higher": (df["cpi_yoy"].diff(12), 1),
        "real_wage_lower": (df["real_wage_rate"].diff(12), -1),
    }

    flags = pd.DataFrame(index=df.index)
    for name, (chg, sign) in changes.items():
        flags[name] = ((chg * sign) > 0).astype(float).where(chg.notna())

    count = flags.sum(axis=1, min_count=len(FLAG_NAMES))
    indicator = count.rolling(3, min_periods=3).mean()
    return df, flags, count, indicator
