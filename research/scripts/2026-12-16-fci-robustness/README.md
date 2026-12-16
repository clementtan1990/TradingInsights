# Scripts for `notes/2026-12-16-fci-robustness.md`

Run them from a scratch directory, not from the repo:

```bash
REPO=/path/to/TradingInsights
mkdir -p work/research work/build && cd work/build && cp -r $REPO/insights $REPO/paulsenFCI.py . && python paulsenFCI.py && cd ..
curl -s "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQ100&cosd=1985-01-01" -o research/ndx_daily.csv
cp $REPO/research/scripts/2026-12-16-fci-robustness/*.py research/
for s in part1 part1b part1c part2 part3; do REPO=$REPO python research/$s.py; done
```

- `part1*.py`: FCI vs forward drawdowns and volatility (AUC, conditional tables, regressions, episode study)
- `part2.py`: parameter grid (threshold × MA × smoothing; AND vs graduated)
- `part3.py`: MA8 anomaly, ensembles, core-floor variants, veto episodes, block bootstrap, random-veto test
