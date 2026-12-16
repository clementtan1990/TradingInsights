exec(open('research/credit.py').read())
px=df.nasdaq100; r=px.pct_change(fill_method=None); cash=df.tbill_3m/1200
T=trend(px); F=(fci<6).astype(float).where(fci.notna())
mask=F.shift(1).notna()&px.rolling(12).mean().shift(1).notna()&r.notna()&spread_d.reindex(px.index).diff(12).shift(1).notna()
print('sample',mask[mask].index[0].date(),mask.sum())
for lab,s in [('monthly avg BAA-GS10',spread_m.reindex(px.index)),('month-end BAA10Y',spread_d.reindex(px.index))]:
    res={}
    for nm,sg in [('trend',T),('live FCI AND trend',F*T)]+[(f'{k}{w} th{th}: AND live',F*T*credit_vote(s,k,w,th)) for k,w,th in [('chg',6,0.0),('chg',6,0.5),('ma',12,0.0),('ma',3,0.25)]]+[(f'{k}{w} th{th}: 3-vote mean',(F+T+credit_vote(s,k,w,th))/3) for k,w,th in [('chg',6,0.0),('ma',12,0.0)]]:
        rr,pp=bt(sg,r,cash); res[nm]=stats(rr,pp,cash,mask)
    print('\n',lab); print(pd.DataFrame(res).T[['cagr','sharpe','maxdd','inmkt','sw']].round(3))
# latest readings
print('\nlatest spreads: BAA10Y month-end', spread_d.tail(7).round(2).to_dict())
print('6m chg (monthly avg):', round(spread_m.diff(6).iloc[-1],2), ' BAA-GS10 last', round(spread_m.iloc[-1],2), ' 5y pctile', round((spread_m.iloc[-60:]<=spread_m.iloc[-1]).mean(),2))
