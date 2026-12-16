# RAAM replication (`notes/2026-12-16-raam-ranked-momentum.md`)

1. Download daily data from Yahoo Finance into `~/.cache/tradinginsights/yahoo/<TICKER>.json`:
   ```bash
   mkdir -p ~/.cache/tradinginsights/yahoo && cd ~/.cache/tradinginsights/yahoo
   for t in VV IJH IJR EFA EEM RWR DBC VAW AGG TIP IGOV SHY SPY QQQ; do curl -s -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/$t?period1=0&period2=9999999999&interval=1d&events=div%7Csplit&includeAdjustedClose=true" -o $t.json; done
   ```
2. Put `TB3MS.csv` from FRED in `~/.cache/tradinginsights/` (the research harness does this automatically).
3. Run `python raam.py` from a scratch directory.
