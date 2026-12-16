# Scripts for `notes/2026-12-16-credit-spreads.md`

Set up the work directory as in `../2026-12-16-fci-robustness/README.md` (build plus
`part1.py`, which creates `research/p1_panel.csv`, and `part1c.py`, which creates
`research/episodes.csv`). Then download the extra series and run:

```bash
for id in BAA GS10 TB3MS BAA10Y NASDAQCOM; do curl -s "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id" -o research/$id.csv; done
cp $REPO/research/scripts/2026-12-16-credit-spreads/*.py research/
for s in credit1 credit2 credit3 credit4 credit5 credit6 credit7; do REPO=$REPO python research/$s.py; done
```

- `credit.py`: shared loaders and helpers (exec'd by the others)
- `credit1.py`: AUC, volatility regressions, vote correlations
- `credit2.py`: grid of change/MA rules × thresholds × combinations (monthly average spread)
- `credit3.py`: forward returns by spread-change bucket; episode timing
- `credit4.py`: Nasdaq Composite 1972–2026 incl. the unseen 1972–86 period
- `credit5.py`: monthly average vs month-end BAA10Y
- `credit6.py`: month-end MA-window plateau, sub-periods, bootstrap, episode returns
- `credit7.py`: Nasdaq Composite out-of-sample check of the best variant
