exec(open('research/credit.py').read())
ncm=me(rd('NASDAQCOM')); tb=TB.copy()
px=ncm; r=px.pct_change(fill_method=None); cash=(tb/1200).reindex(px.index); T=trend(px)
# pre-1986: only monthly-average BAA-GS10 exists. 1986+: compare both measurements
for lab,s in [('monthly avg BAA-GS10',spread_m.reindex(px.index)),('month-end BAA10Y',spread_d.reindex(px.index))]:
    for a,b in [('1972-01','1986-12'),('1987-07','2004-12'),('2005-01','2026-11')]:
        mask=pd.Series(False,index=px.index); mask.loc[a:b]=True; mask&=T.shift(1).notna()&s.rolling(18).mean().shift(1).notna()&r.notna()
        if mask.sum()<60: continue
        res={}
        for nm,sg in [('buy&hold',pd.Series(1.0,index=px.index)),('trend',T)]+[(f'mean(trend,credit ma{w})',(T+credit_vote(s,'ma',w,0.0))/2) for w in (9,12,18)]:
            rr,pp=bt(sg,r,cash); res[nm]=stats(rr,pp,cash,mask)
        print(f'\nNasdaq Composite, {lab}, {a}..{b} ({mask.sum()}m)'); print(pd.DataFrame(res).T[['cagr','sharpe','maxdd','inmkt']].round(3))
