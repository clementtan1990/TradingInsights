import pandas as pd, numpy as np
P=pd.read_csv('research/p1_panel.csv',index_col=0,parse_dates=True)
sp_=pd.read_csv('build/docs/data/strategy_panel.csv',index_col=0,parse_dates=True)
d=pd.read_csv('research/ndx_daily.csv',index_col=0,parse_dates=True,na_values='.').iloc[:,0].dropna()
d=d[d.index<'2026-12-01']
hi=d.rolling(252,min_periods=1).max(); dd=d/hi-1
inep=dd<=-0.2
# group contiguous episodes, merge gaps < 60 trading days
eps=[];start=None;last=None
for t,v in inep.items():
    if v:
        if start is None or (d.index.get_loc(t)-d.index.get_loc(last))>60: 
            if start is not None: eps.append((start,last))
            start=t
        last=t
if start is not None: eps.append((start,last))
M=lambda t: pd.Timestamp(t).to_period('M').to_timestamp()
rows=[]
for s,e in eps:
    pk=d.loc[:s].iloc[-252:].idxmax(); seg=d.loc[pk:e]; tr=seg.idxmin()
    after=sp_.loc[M(pk)-pd.DateOffset(months=6):M(tr)]
    first=lambda col: next((i.strftime('%Y-%m') for i,v in after[col].items() if v==0),'-')
    win=sp_.loc[M(pk)+pd.DateOffset(months=1):M(tr)]
    ep=lambda k: round((1+win[f'{k}_ret'].fillna(0)).prod()-1,2)
    w=P.loc[M(pk)-pd.DateOffset(months=6):M(pk)]
    rows.append(dict(peak=pk.date(),trough=tr.date(),depth=round(d[tr]/d[pk]-1,2),fci_at_peak=round(P.fci.get(M(pk),np.nan),2),
       fci_max_pre6m=round(w.fci.max(),2),fci_off=first('fci_ok'),trend_off=first('trend_ok'),
       bh=ep('buy_hold'),trend=ep('trend'),fci=ep('fci'),both=ep('fci_trend')))
T=pd.DataFrame(rows); print(T.to_string(index=False)); T.to_csv('research/episodes.csv',index=False)
