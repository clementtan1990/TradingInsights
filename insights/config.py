"""All model configuration in one place."""
from pathlib import Path

START_DATE = "1967-01-01"  # FCI from 1970, as in Paulsen's charts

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
    "wage_nominal": "AHETPI",  # nominal $/hr, production workers; deflated by CPI in signals.py
    "wage_all": "CES0500000003",  # nominal $/hr, all private employees (from 2006); preferred where available
    # Proxies used only before the primary series exist (FCI history 1970-1982)
    "1y_trsy": "DGS1",  # stands in for the 2y yield before June 1976
    "fed_deficit_nipa": "FGDEF",  # NIPA federal net lending, quarterly SAAR; before the Treasury series (1980)
    # Charting / backtest
    "recessions": "USREC",
    "nasdaq100": "NASDAQ100",
    "tbill_3m": "TB3MS",  # % annualised, monthly average
    # Suite v1 (shadow): yield-curve vote uses GS10 - TB3MS (both monthly averages)
    "gs10": "GS10",
    # Suite v2 (shadow): real policy rate and Chicago Fed financial conditions
    "fed_funds": "FEDFUNDS",  # monthly average of the daily effective rate, known at month end
    "core_cpi": "CPILFESL",
    "nfci": "NFCI",  # weekly (Friday), published the following Wednesday
}

# Suite v1 (shadow-tracked; see research/notes/2026-12-16-indicator-suite-batch1.md)
VOL_TARGET = 0.20          # volatility scaler = min(1, VOL_TARGET / realised vol of the month)
EXPOSURE_STEP = 0.10       # suite exposures are rounded to 10% steps
CORE_FLOOR_DISPLAY = 0.50  # also shown: suite v1 with a 50% core that is always held

# Suite v2 (shadow-tracked; see research/notes/2026-12-23-stress-candidates.md and
# research/notes/2026-12-24-attribution-and-main-street-meter.md). Three equal families:
# price (trend), policy (FCI, real rate), markets (curve, NFCI); x vol scaler; 1/3 steps.
REAL_RATE_MAX = 2.0     # real-rate vote on when fed funds minus core CPI y/y is below this (pct points)
NFCI_MAX = 0.0          # NFCI vote on when financial conditions are looser than average (NFCI < 0)
SUITE_V2_STEP = 1 / 3   # exposures 0, 33%, 67%, 100%

# Days between an observation's date and its publication, applied before month-end sampling.
PUBLICATION_DELAY_DAYS = {"nfci": 5}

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
    "wage_all": 1,
    "1y_trsy": 0,
    "fed_deficit_nipa": 4,  # quarter dated at its first month; advance estimate ~1 month after quarter end
    "nasdaq100": 0,
    "fed_funds": 0,
    "core_cpi": 1,
    "nfci": 0,  # publication delay handled by PUBLICATION_DELAY_DAYS
}

# ---------------------------------------------------------------- VWRA model (second dashboard, docs/vwra.html)
# Signal index: MSCI ACWI price index in USD (daily from 1988). VWRA tracks the FTSE All-World,
# which moves almost identically (monthly return correlation 0.99 since 2019).
# Research: research/notes/2026-12-17-vwra-tactical-model.md
VWRA_INDEX = "^892400-USD-STRD"
VWRA_TICKER = "VWRA.L"  # the ETF itself (LSE, USD, accumulating): used for the forward record
VWRA_CORE = 0.50  # the "Live Rule + 50% Core" variant always holds this share
VWRA_BACKTEST_START = "1988-01-01"
