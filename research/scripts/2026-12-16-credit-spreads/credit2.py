exec(open('research/credit.py').read())
px=df.nasdaq100; r=px.pct_change(fill_method=None); cash=df.tbill_3m/1200
s=spread_m.reindex(px.index)
T=trend(px); F=(fci<6).astype(float).where(fci.notna())
mask=F.shift(1).notna()&px.rolling(12).mean().shift(1).notna()&r.notna()&s.diff(12).shift(1).notna()
print('sample',mask[mask].index[0].date(),mask[mask].index[-1].date(),mask.sum())
rows=[]
for kind in ('chg','ma'):
    for win in (3,6,12):
        for th in (0.0,0.25,0.5):
            C=credit_vote(s,kind,win,th)
            for comb,sig in [('credit only',C),('credit AND trend',C*T),('3-vote mean',(F+T+C)/3),('2 of 3',((F+T+C)>=2).astype(float).where(F.notna()&T.notna()&C.notna())),('all 3 AND',F*T*C)]:
                rr,pp=bt(sig,r,cash); rows.append(dict(kind=kind,win=win,th=th,comb=comb,**stats(rr,pp,cash,mask)))
G=pd.DataFrame(rows); G.to_csv('research/credit_grid.csv',index=False)
base={}
for name,sig in [('buy&hold',pd.Series(1.0,index=px.index)),('trend only',T),('FCI AND trend (live)',F*T),('2-vote mean FCI/trend',(F+T)/2)]:
    rr,pp=bt(sig,r,cash); base[name]=stats(rr,pp,cash,mask)
B=pd.DataFrame(base).T; print(B.round(3))
for comb in ['credit only','credit AND trend','3-vote mean','2 of 3','all 3 AND']:
    S=G[G.comb==comb]
    print(f'\n--- {comb}: Sharpe (rows kind/win, cols th) ---'); print(S.pivot_table(index=['kind','win'],columns='th',values='sharpe').round(2))
    print(f'    MaxDD'); print(S.pivot_table(index=['kind','win'],columns='th',values='maxdd').round(2))
    print(f'    CAGR'); print(S.pivot_table(index=['kind','win'],columns='th',values='cagr').round(3))
    print(f'    in mkt'); print(S.pivot_table(index=['kind','win'],columns='th',values='inmkt').round(2))
