exec(open('research/credit.py').read())
px=df.nasdaq100; r=px.pct_change(fill_method=None); cash=df.tbill_3m/1200
s=spread_m.reindex(px.index)
P=pd.read_csv('research/p1_panel.csv',index_col=0,parse_dates=True)
P['chg6']=s.diff(6); P['dev12']=s-s.rolling(12).mean(); P['fret12']=P.px.shift(-12)/P.px-1; P['fret3']=P.px.shift(-3)/P.px-1
P['cv']=np.select([P.chg6<=0,P.chg6<=0.5],[ 'tightening','widening <=0.5pp'],'widening >0.5pp'); P.loc[P.chg6.isna(),'cv']=np.nan
print('Forward outcomes by 6m spread change:')
print(P.dropna(subset=['cv']).groupby('cv').agg(months=('px','size'),fret3=('fret3','mean'),fret12=('fret12','mean'),p_dd20=('fmdd12',lambda x:(x<=-0.2).mean()),fvol3=('fvol3','mean')).round(3))
# episode coverage: credit vote chg6>0 (th 0) and ma3 th .25
E=pd.read_csv('research/episodes.csv',parse_dates=['peak','trough'])
E=E.drop_duplicates('peak',keep='last')
C0=credit_vote(s,'chg',6,0.0); C1=credit_vote(s,'ma',3,0.25); T=trend(px)
M=lambda t: pd.Timestamp(t).to_period('M').to_timestamp()
def off_on(sig,pk,tr):
    w=sig.loc[M(pk)-pd.DateOffset(months=6):M(tr)]; off=next((i for i,v in w.items() if v==0),None)
    w2=sig.loc[M(tr):]; on=next((i for i,v in w2.items() if v==1),None)
    lead=None if off is None else (off.to_period('M')-M(pk).to_period('M')).n
    lag=None if on is None else (on.to_period('M')-M(tr).to_period('M')).n
    return lead,lag
rows=[]
for _,e in E.iterrows():
    row=dict(peak=e.peak.date(),depth=e.depth)
    for nm,sg in [('trend',T),('credit_chg6',C0),('credit_ma3>.25',C1)]:
        ld,lg=off_on(sg,e.peak,e.trough); row[nm+' off(m vs peak)']=ld; row[nm+' back on(m after trough)']=lg
    # NDX return from trough to re-entry month for credit_chg6
    rows.append(row)
print(pd.DataFrame(rows).to_string(index=False))
