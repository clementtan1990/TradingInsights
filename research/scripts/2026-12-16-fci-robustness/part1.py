import sys; sys.path.insert(0, __import__('os').environ.get('REPO', '.'))
import pandas as pd, numpy as np
from insights.signals import build_paulsen_fci
pd.set_option('display.width',200)
raw=pd.read_csv('build/docs/data/raw_fred_data.csv',index_col=0,parse_dates=True)
df,flags,count,fci=build_paulsen_fci(raw)
d=pd.read_csv('research/ndx_daily.csv',index_col=0,parse_dates=True,na_values='.').iloc[:,0].dropna()
d=d[d.index<'2026-12-01']
lr=np.log(d).diff()
mon=d.groupby(d.index.to_period('M')).last(); mon.index=mon.index.to_timestamp()
ma10=mon.rolling(10).mean()
P=pd.DataFrame({'fci':fci,'px':mon,'trend_off':(mon<ma10).astype(float).where(ma10.notna())}).dropna(subset=['px'])
# trailing 3m realised vol, forward targets
per=d.index.to_period('M')
def fwd_stats(t,h):
    end=t.to_period('M'); s=d[(per>end)&(per<=end+h)]
    if (per<=end+h).sum()==0 or (end+h)>per.max(): return np.nan,np.nan
    p0=d[per<=end].iloc[-1]; path=pd.concat([pd.Series([p0]),s.reset_index(drop=True)])
    mdd=(path/path.cummax()-1).min()
    vol=np.log(path).diff().std()*np.sqrt(252)
    return mdd,vol
for h in (3,6,12):
    res=[fwd_stats(t,h) for t in P.index]
    P[f'fmdd{h}']=[r[0] for r in res]; P[f'fvol{h}']=[r[1] for r in res]
P['tvol3']=[lr[(per<=t.to_period('M'))&(per>t.to_period('M')-3)].std()*np.sqrt(252) for t in P.index]
P=P.loc['1987-01-01':]
P.to_csv('research/p1_panel.csv')
print('months',len(P.dropna(subset=['fci'])), P.index[0].date(), P.index[-1].date())

def auc(score, y):
    m=score.notna()&y.notna(); s=score[m]; y=y[m].astype(bool)
    r=s.rank(); n1=y.sum(); n0=(~y).sum()
    return (r[y].sum()-n1*(n1+1)/2)/(n1*n0)
print('\n=== AUC for "next-h-month max drawdown worse than X" (0.5 = coin flip) ===')
for h,x in [(6,-0.15),(12,-0.20),(12,-0.30)]:
    y=P[f'fmdd{h}']<=x; y=y.where(P[f'fmdd{h}'].notna())
    print(f'h={h}m DD<={x:.0%}: base rate {y.mean():.0%} | FCI {auc(P.fci,y):.2f} | trend_off {auc(P.trend_off,y):.2f} | trailing vol {auc(P.tvol3,y):.2f} | FCI>=6 {auc((P.fci>=6).astype(float).where(P.fci.notna()),y):.2f}')
print('\n=== Conditional forward outcomes by FCI level (rounded) ===')
P['fci_b']=P.fci.round().clip(2,7)
g=P.groupby('fci_b').agg(months=('px','size'),fmdd12_med=('fmdd12','median'),p_dd20=('fmdd12',lambda s:(s<=-0.2).mean()),fvol12=('fvol12','mean'),fvol3=('fvol3','mean'))
print(g.round(3))
print('\n=== by trend state ===')
print(P.groupby('trend_off').agg(months=('px','size'),fmdd12_med=('fmdd12','median'),p_dd20=('fmdd12',lambda s:(s<=-0.2).mean()),fvol3=('fvol3','mean')).round(3))
print('\n=== 2x2 FCI>=6 x trend ===')
P['fci_hi']=(P.fci>=6)
print(P.dropna(subset=['fci']).groupby(['fci_hi','trend_off']).agg(months=('px','size'),p_dd20=('fmdd12',lambda s:(s<=-0.2).mean()),fmdd12_med=('fmdd12','median'),fvol3=('fvol3','mean'),fret12=('px',lambda s: np.nan)).round(3))
# forward 12m return
P['fret12']=P.px.shift(-12)/P.px-1; P['fret1']=P.px.shift(-1)/P.px-1
print(P.dropna(subset=['fci']).groupby(['fci_hi','trend_off'])[['fret1','fret12']].mean().round(3))
print('\n=== Volatility: does FCI add info beyond trailing vol? (OLS on log vol) ===')
import numpy.linalg as la
Q=P.dropna(subset=['fci','tvol3','fvol3','fvol12'])
for tgt in ['fvol3','fvol12']:
    y=np.log(Q[tgt]); 
    for cols in (['tvol3'],['tvol3','fci'],['tvol3','fci','trend_off']):
        X=np.column_stack([np.ones(len(Q))]+[np.log(Q[c]) if c=='tvol3' else Q[c] for c in cols])
        b,*_=la.lstsq(X,y,rcond=None); r2=1-((y-X@b)**2).sum()/((y-y.mean())**2).sum()
        print(tgt, cols, 'R2', round(r2,3), 'coefs', np.round(b[1:],3))
    print(tgt,'spearman FCI',round(Q.fci.corr(Q[tgt],method='spearman'),3),'trailing vol',round(Q.tvol3.corr(Q[tgt],method='spearman'),3))
