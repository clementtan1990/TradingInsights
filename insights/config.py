"""All model configuration in one place."""
from pathlib import Path

START_DATE = "1980-01-01"

OUTPUT_DIR = Path("docs")
ASSET_DIR = OUTPUT_DIR / "assets"
DATA_DIR = OUTPUT_DIR / "data"

# Paulsen FCI thresholds (3-month average of the 8-component count)
FCI_UPPER = 6  # restrictive: at or above this, the FCI filter is off
FCI_LOWER = 2  # easy: plotted only, not used in a rule yet

TREND_MA_MONTHS = 10

# Cost per unit of position change (0.10% per full switch)
COST_PER_TURNOVER = 0.001

# FRED series. Monthly values are the last observation in each month.
MAPPING = {
    # Policy-linked variables
    "10y_trsy": "DGS10",
    "2y_trsy": "DGS2",
    "fed_deficit": "MTSDS133FMS",
    "real_m2": "M2REAL",
    # Macro pressure variables
    "oil": "WTISPLC",
    "cpi": "CPIAUCSL",
    "wage_nominal": "AHETPI",  # nominal $/hr; deflated by CPI in signals.py
    # Charting / backtest
    "recessions": "USREC",
    "nasdaq100": "NASDAQ100",
    "tbill_3m": "TB3MS",  # % annualised, monthly average
    # Suite v1 (shadow): yield-curve vote uses GS10 - TB3MS (both monthly averages)
    "gs10": "GS10",
}

# Suite v1 (shadow-tracked; see research/notes/2026-12-16-indicator-suite-batch1.md)
VOL_TARGET = 0.20          # volatility scaler = min(1, VOL_TARGET / realised vol of the month)
EXPOSURE_STEP = 0.10       # suite exposures are rounded to 10% steps
CORE_FLOOR_DISPLAY = 0.50  # also shown: suite v1 with a 50% core that is always held

# Months by which each input is shifted before it is used in a signal, so the
# signal for month t only contains data published by the end of month t.
# Conservative approximations of the release calendars:
#   CPI ~2 weeks after month end, M2 (H.6) ~4 weeks, Treasury Monthly Statement
#   ~8 business days, wages with the jobs report (first Friday), WTI monthly
#   average early next month. Market prices are known at month end.
RELEASE_LAG_MONTHS = {
    "10y_trsy": 0,
    "2y_trsy": 0,
    "fed_deficit": 1,
    "real_m2": 1,
    "oil": 1,
    "cpi": 1,
    "wage_nominal": 1,
    "nasdaq100": 0,
}

# ---------------------------------------------------------------- VWRA model (second dashboard, docs/vwra.html)
# Signal index: MSCI ACWI price index in USD (daily from 1988). VWRA tracks the FTSE All-World,
# which moves almost identically (monthly return correlation 0.99 since 2019).
# Research: research/notes/2026-12-17-vwra-tactical-model.md
VWRA_INDEX = "^892400-USD-STRD"
VWRA_TICKER = "VWRA.L"  # the ETF itself (LSE, USD, accumulating): used for the forward record
VWRA_CORE = 0.50  # the "Live Rule + 50% Core" variant always holds this share
VWRA_BACKTEST_START = "1988-01-01"
