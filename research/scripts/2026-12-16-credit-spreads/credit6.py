exec(open('research/credit.py').read())
px=df.nasdaq100; r=px.pct_change(fill_method=None); cash=df.tbill_3m/1200
T=trend(px); F=(fci<6).astype(float).where(fci.notna()); s=spread_d.reindex(px.index)
mask=F.shift(1).notna()&px.rolling(18).mean().shift(1).notna()&r.notna()&s.rolling(18).mean().shift(1).notna()
print('sample',mask[mask].index[0].date(),mask.sum())
r2,p2=bt((F+T)/2,r,cash); rl,pl=bt(F*T,r,cash); rt,pt=bt(T,r,cash)
rows=[]
for k,ws in [('ma',(6,9,12,18)),('chg',(3,6,12))]:
    for w in ws:
        C=credit_vote(s,k,w,0.0)
        for comb,sg in [('3-vote mean',(F+T+C)/3),('AND live',F*T*C),('credit AND trend',C*T)]:
            rr,pp=bt(sg,r,cash); st=stats(rr,pp,cash,mask)
            for a,b in [('1987','2004'),('2005','2026')]:
                m2=mask.copy(); m2[:]=False; m2.loc[a:b]=True; m2&=mask; st[f'sh_{a}']=stats(rr,pp,cash,m2)['sharpe']
            rows.append(dict(vote=f'{k}{w}',comb=comb,**st))
G=pd.DataFrame(rows)
ref={}
for nm,(rr,pp) in {'trend':(rt,pt),'live AND':(rl,pl),'2-vote mean':(r2,p2)}.items():
    st=stats(rr,pp,cash,mask)
    for a,b in [('1987','2004'),('2005','2026')]:
        m2=mask.copy(); m2[:]=False; m2.loc[a:b]=True; m2&=mask; st[f'sh_{a}']=stats(rr,pp,cash,m2)['sharpe']
    ref[nm]=st
print(pd.DataFrame(ref).T[['cagr','sharpe','maxdd','inmkt','sh_1987','sh_2005']].round(3))
for comb in ['3-vote mean','AND live','credit AND trend']:
    print('\n',comb); print(G[G.comb==comb].set_index('vote')[['cagr','sharpe','maxdd','inmkt','sw','sh_1987','sh_2005']].round(3))
# bootstrap: 3-vote mean (ma12) vs 2-vote mean, and AND live+credit(ma12) vs live AND
C=credit_vote(s,'ma',12,0.0)
r3,_=bt((F+T+C)/3,r,cash); ra3,_=bt(F*T*C,r,cash)
rng=np.random.default_rng(7); L=24
def sh(x,c): return (x-c).mean()/x.std()*12**.5
for nm,A,B in [('3-vote mean vs 2-vote mean',r3,r2),('live AND + credit vs live AND',ra3,rl)]:
    a=A[mask].values;b=B[mask].values;c=cash[mask].values;n=len(a);ds=[]
    for _ in range(5000):
        st=rng.integers(0,n-L,size=n//L+1); idx=np.concatenate([np.arange(x,x+L) for x in st])[:n]; ds.append(sh(a[idx],c[idx])-sh(b[idx],c[idx]))
    ds=np.array(ds); print(f'{nm}: dSharpe point {sh(a,c)-sh(b,c):.3f}, boot median {np.median(ds):.3f}, 90% CI [{np.percentile(ds,5):.3f},{np.percentile(ds,95):.3f}], P>0 {(ds>0).mean():.0%}')
# episodes for ma12 month-end vote
E=pd.read_csv('research/episodes.csv',parse_dates=['peak','trough']).drop_duplicates('peak',keep='last')
M=lambda t: pd.Timestamp(t).to_period('M').to_timestamp()
print('\nEpisode returns, peak+1..trough months:')
out=[]
for _,e in E.iterrows():
    w=slice(M(e.peak)+pd.DateOffset(months=1),M(e.trough))
    f=lambda x: round((1+x[w].fillna(0)).prod()-1,2)
    out.append(dict(peak=e.peak.date(),bh=f(r),trend=f(rt),live=f(rl),mean2=f(r2),mean3_credit=f(r3),live_plus_credit=f(ra3),credit_on_at_peak=C.get(M(e.peak))))
print(pd.DataFrame(out).to_string(index=False))
print('credit vote now (Nov 2026):', C.iloc[-1], ' spread', round(s.iloc[-1],2), ' 12m avg', round(s.rolling(12).mean().iloc[-1],2))
