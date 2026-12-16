exec(open('research/credit.py').read())
ncm=me(rd('NASDAQCOM')); tb=TB.copy(); tb.index=tb.index.to_period('M').to_timestamp()
d=rd('NASDAQCOM'); d=d[d.index<'2026-12-01']; per=d.index.to_period('M')
def panel(px, s, start, end):
    P=pd.DataFrame({'px':px,'s':s}).loc[start:end].copy()
    P['chg6']=s.diff(6).reindex(P.index); P['fret12']=px.shift(-12).reindex(P.index)/P.px-1; P['fret3']=px.shift(-3).reindex(P.index)/P.px-1
    # fwd 12m maxdd from monthly closes of daily series
    out=[]
    for t in P.index:
        e=t.to_period('M'); seg=d[(per>e)&(per<=e+12)]
        if e+12>per.max(): out.append(np.nan); continue
        p0=d[per<=e].iloc[-1]; path=np.r_[p0,seg.values]; out.append((path/np.maximum.accumulate(path)-1).min())
    P['fmdd12']=out
    P['cv']=np.select([P.chg6<=0,P.chg6<=0.5],['tightening','widening <=0.5pp'],'widening >0.5pp'); P.loc[P.chg6.isna(),'cv']=np.nan
    return P
agg=dict(months=('px','size'),fret3=('fret3','mean'),fret12=('fret12','mean'),p_dd20=('fmdd12',lambda x:(x<=-0.2).mean()))
for a,b,lab in [('1972-01','1986-12','Nasdaq Composite 1972-86 (unseen)'),('1987-01','2004-12','Nasdaq Comp 1987-2004'),('2005-01','2026-11','Nasdaq Comp 2005-26')]:
    P=panel(ncm,spread_m,a,b); print('\n',lab); print(P.dropna(subset=['cv']).groupby('cv').agg(**agg).round(3))
# Backtests on Nasdaq Composite 1972-1986 (FCI not fully available) : trend vs credit votes
px=ncm; r=px.pct_change(fill_method=None); cash=(tb/1200).reindex(px.index)
s=spread_m.reindex(px.index); T=trend(px)
C_w=credit_vote(s,'chg',6,0.0)
C_nm=((s.diff(6)<=0)|(s.diff(6)>0.5)).astype(float).where(s.diff(6).notna())  # non-monotonic: off only for mild widening
for a,b in [('1972-01','1986-12'),('1987-01','2004-12'),('2005-01','2026-11'),('1972-01','2026-11')]:
    mask=pd.Series(False,index=px.index); mask.loc[a:b]=True; mask&=T.shift(1).notna()&C_w.shift(1).notna()&r.notna()
    res={}
    for nm,sg in [('buy&hold',pd.Series(1.0,index=px.index)),('trend',T),('credit widening off',C_w),('credit mild-widening off',C_nm),('trend AND credit-w',T*C_w),('trend AND credit-nm',T*C_nm),('mean(trend,credit-nm)',(T+C_nm)/2)]:
        rr,pp=bt(sg,r,cash); res[nm]=stats(rr,pp,cash,mask)
    print(f'\nNasdaq Composite backtest {a}..{b}'); print(pd.DataFrame(res).T[['cagr','vol','sharpe','maxdd','inmkt','sw']].round(3))
