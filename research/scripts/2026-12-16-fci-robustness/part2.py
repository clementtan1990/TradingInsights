import sys; sys.path.insert(0, __import__('os').environ.get('REPO', '.'))
import pandas as pd, numpy as np
from insights.signals import build_paulsen_fci
raw=pd.read_csv('build/docs/data/raw_fred_data.csv',index_col=0,parse_dates=True)
df,flags,count,fci3=build_paulsen_fci(raw)
px=df.nasdaq100; r=px.pct_change(fill_method=None); cash=df.tbill_3m/1200
COST=0.001
def bt(sig):
    pos=sig.shift(1); to=pos.diff().abs().fillna(0)
    return (pos*r+(1-pos)*cash-COST*to).where(pos.notna()), pos
def stats(ret,pos,mask):
    ret=ret[mask]; pos=pos[mask]; c=cash[mask]; eq=(1+ret).cumprod(); y=len(ret)/12
    vol=ret.std()*12**.5
    return dict(cagr=eq.iloc[-1]**(1/y)-1, vol=vol, sharpe=(ret-c).mean()*12/vol, maxdd=(eq/eq.cummax()-1).min(), inmkt=pos.mean(), sw=int((pos.diff().abs()>0).sum()))
fci_s={1:count, 3:fci3, 6:count.rolling(6).mean()}
def trend(n): ma=px.rolling(n).mean(); return (px>ma).astype(float).where(ma.notna())
def fciok(th,sm): f=fci_s[sm]; return (f<th).astype(float).where(f.notna())
# common sample: all variants live
mask=pd.Series(True,index=px.index)
for sm in fci_s: mask&=fci_s[sm].shift(1).notna()
mask&=px.rolling(12).mean().shift(1).notna()&r.notna()
print('sample',mask[mask].index[0].date(),'to',mask[mask].index[-1].date(),mask.sum(),'months')
bh=stats(r.where(mask),pd.Series(1.0,index=r.index),mask)
print('buy&hold', {k:round(v,3) for k,v in bh.items()})
rows=[]
for n in (6,8,10,12):
    rt,pt=bt(trend(n)); st=stats(rt,pt,mask); rows.append(dict(rule='trend only',ma=n,th='-',sm='-',**st))
    for th in (5,6,7):
        for sm in (1,3,6):
            ra,pa=bt(fciok(th,sm)*trend(n)); rows.append(dict(rule='AND',ma=n,th=th,sm=sm,**stats(ra,pa,mask)))
            rg,pg=bt(0.5*fciok(th,sm)+0.5*trend(n)); rows.append(dict(rule='graduated 50/50',ma=n,th=th,sm=sm,**stats(rg,pg,mask)))
G=pd.DataFrame(rows); G.to_csv('research/grid.csv',index=False)
fmt=lambda x: x.round(3)
print('\n--- trend only by MA ---'); print(fmt(G[G.rule=='trend only'].drop(columns=['th','sm'])).to_string(index=False))
for rule in ['AND','graduated 50/50']:
    S=G[G.rule==rule]
    print(f'\n--- {rule}: Sharpe grid (rows MA, cols threshold), FCI smoothing 3m ---')
    print(S[S.sm==3].pivot(index='ma',columns='th',values='sharpe').round(2))
    print(f'--- {rule}: CAGR grid, sm=3 ---'); print(S[S.sm==3].pivot(index='ma',columns='th',values='cagr').round(3))
    print(f'--- {rule}: MaxDD grid, sm=3 ---'); print(S[S.sm==3].pivot(index='ma',columns='th',values='maxdd').round(2))
    print(f'--- {rule}: Sharpe by smoothing (MA10) ---'); print(S[S.ma==10].pivot(index='sm',columns='th',values='sharpe').round(2))
# share of AND variants beating trend-only (same MA) on Sharpe / maxDD
T=G[G.rule=='trend only'].set_index('ma')
for rule in ['AND','graduated 50/50']:
    S=G[G.rule==rule].copy(); S['d_sh']=S.sharpe-S.ma.map(T.sharpe); S['d_dd']=S.maxdd-S.ma.map(T.maxdd); S['d_cagr']=S.cagr-S.ma.map(T.cagr)
    print(f'\n{rule} vs trend-only (same MA), 36 variants: Sharpe better in {(S.d_sh>0).mean():.0%}, median dSharpe {S.d_sh.median():.3f}, median dCAGR {S.d_cagr.median():.3%}, median dMaxDD {S.d_dd.median():.3f}')
