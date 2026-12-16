import pandas as pd, numpy as np
P=pd.read_csv('research/p1_panel.csv',index_col=0,parse_dates=True)
Q=P.dropna(subset=['fci','tvol3','fvol3','fvol12'])
sp=lambda a,b: a.rank().corr(b.rank())
for t in ['fvol3','fvol12','fmdd12']:
    print(t,'rank corr: FCI',round(sp(Q.fci,Q[t]),2),' trailing vol',round(sp(Q.tvol3,Q[t]),2),' trend_off',round(sp(Q.trend_off,Q[t]),2))
# sub-period AUC stability
def auc(score,y):
    m=score.notna()&y.notna(); s=score[m]; y=y[m].astype(bool); r=s.rank(); n1=y.sum(); n0=(~y).sum()
    return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
for a,b in [('1987','2004'),('2005','2026')]:
    S=P.loc[a:b]; y=(S.fmdd12<=-0.2).where(S.fmdd12.notna())
    print(a,b,'AUC dd20 FCI',round(auc(S.fci,y),2),'trend',round(auc(S.trend_off,y),2),'tvol',round(auc(S.tvol3,y),2),'base',round(y.mean(),2))

# Drawdown episodes (daily, >20% peak-to-trough)
d=pd.read_csv('research/ndx_daily.csv',index_col=0,parse_dates=True,na_values='.').iloc[:,0].dropna()
d=d[d.index<'2026-12-01']
eps=[]; peak=d.iloc[0]; pk=d.index[0]; trough=peak; tr=pk; inDD=False
for t,v in d.items():
    if v>peak:
        if inDD and trough/peak-1<=-0.2: eps.append((pk,tr,trough/peak-1,t))
        peak,pk,trough,tr,inDD=v,t,v,t,False
    elif v<trough: trough,tr=v,t
    if v/peak-1<-0.05: inDD=True
if trough/peak-1<=-0.2: eps.append((pk,tr,trough/peak-1,None))
sp_=pd.read_csv('build/docs/data/strategy_panel.csv',index_col=0,parse_dates=True)
M=lambda t: pd.Timestamp(t).to_period('M').to_timestamp()
print('\n=== NDX drawdowns > 20% ===')
rows=[]
for pk,tr,dd,rec in eps:
    w=P.loc[M(pk)-pd.DateOffset(months=6):M(pk)]
    fci_pk=P.fci.get(M(pk)); 
    # first month after (or at) peak - 6m where signals turn off
    after=sp_.loc[M(pk)-pd.DateOffset(months=6):M(tr)]
    first=lambda col: next((i for i,v in after[col].items() if v==0),None)
    f_fci=first('fci_ok'); f_tr=first('trend_ok')
    # strategy dd during episode window
    win=sp_.loc[M(pk):M(tr)]
    def epdd(k):
        eq=(1+win[f'{k}_ret'].fillna(0)).cumprod(); return eq.iloc[-1]-1
    rows.append(dict(peak=pk.date(),trough=tr.date(),dd=round(dd,2),fci_at_peak=round(fci_pk,2) if pd.notna(fci_pk) else None,
        fci_max_6m_pre=round(w.fci.max(),2) if w.fci.notna().any() else None,
        fci_off=f_fci.strftime('%Y-%m') if f_fci is not None else '-', trend_off=f_tr.strftime('%Y-%m') if f_tr is not None else '-',
        bh=round(epdd('buy_hold'),2),trend=round(epdd('trend'),2),fci=round(epdd('fci'),2),both=round(epdd('fci_trend'),2)))
print(pd.DataFrame(rows).to_string(index=False))
