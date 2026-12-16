import sys,os; sys.path.insert(0, os.environ.get('REPO','.'))
import pandas as pd, numpy as np
from insights.signals import build_paulsen_fci
pd.set_option('display.width',220)
rd=lambda f: pd.read_csv(f'research/{f}.csv',index_col=0,parse_dates=True,na_values='.').iloc[:,0].dropna()
def me(s, how='last'):
    s=s[s.index<'2026-12-01']; g=s.groupby(s.index.to_period('M')); m=g.last() if how=='last' else g.mean(); m.index=m.index.to_timestamp(); return m
BAA,GS10,TB=rd('BAA'),rd('GS10'),rd('TB3MS')
spread_m=(BAA-GS10).dropna()                  # monthly avg, 1953+
spread_d=me(rd('BAA10Y'))                     # month-end daily, 1986+
raw=pd.read_csv('build/docs/data/raw_fred_data.csv',index_col=0,parse_dates=True)
df,flags,count,fci=build_paulsen_fci(raw)
COST=0.001
def bt(sig, r, cash):
    pos=sig.shift(1); to=pos.diff().abs().fillna(0)
    return (pos*r+(1-pos)*cash-COST*to).where(pos.notna()), pos
def stats(ret,pos,cash,mask):
    ret=ret[mask]; pos=pos[mask]; c=cash[mask]; eq=(1+ret).cumprod(); y=len(ret)/12; vol=ret.std()*12**.5
    return dict(cagr=eq.iloc[-1]**(1/y)-1, vol=vol, sharpe=(ret-c).mean()*12/vol, maxdd=(eq/eq.cummax()-1).min(), inmkt=pos.mean(), sw=int((pos.diff().abs()>0).sum()))
def credit_vote(s, kind, win, th=0.0):
    if kind=='chg': x=s.diff(win); ok=(x<=th)
    elif kind=='ma': ma=s.rolling(win).mean(); x=s-ma; ok=(x<=th)
    return ok.astype(float).where(x.notna())
def trend(px,n=10): ma=px.rolling(n).mean(); return (px>ma).astype(float).where(ma.notna())
def auc(score,y):
    m=score.notna()&y.notna(); s=score[m]; y=y[m].astype(bool); r=s.rank(); n1=y.sum(); n0=(~y).sum()
    return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
