exec(open('research/credit.py').read())
P=pd.read_csv('research/p1_panel.csv',index_col=0,parse_dates=True)
P['spread']=spread_m; P['spread_d']=spread_d
P['chg6']=spread_m.diff(6); P['chg3']=spread_m.diff(3); P['chg12']=spread_m.diff(12); P['dev12']=spread_m-spread_m.rolling(12).mean()
P['lvl_pct60']=spread_m.rolling(60).apply(lambda w:(w<=w[-1]).mean(),raw=True)
print('=== AUC, 1987-2026: next-h drawdown events (higher score = more risk) ===')
cols=['fci','trend_off','tvol3','spread','lvl_pct60','chg3','chg6','chg12','dev12']
for h,x in [(6,-0.15),(12,-0.20),(12,-0.30)]:
    y=(P[f'fmdd{h}']<=x).where(P[f'fmdd{h}'].notna())
    print(f'{h}m<={x:.0%}', {c:round(auc(P[c],y),2) for c in cols})
for a,b in [('1987','2004'),('2005','2026')]:
    S=P.loc[a:b]; y=(S.fmdd12<=-0.2).where(S.fmdd12.notna())
    print(a,b,{c:round(auc(S[c],y),2) for c in ['fci','trend_off','tvol3','chg6','dev12','spread']})
sp=lambda a,b:a.rank().corr(b.rank())
Q=P.dropna(subset=['chg6','fvol3','tvol3'])
print('\nrank corr with fwd vol3: chg6',round(sp(Q.chg6,Q.fvol3),2),' dev12',round(sp(Q.dev12,Q.fvol3),2),' spread',round(sp(Q.spread,Q.fvol3),2),' tvol3',round(sp(Q.tvol3,Q.fvol3),2))
import numpy.linalg as la
for tgt in ['fvol3','fvol12']:
    Q2=Q.dropna(subset=[tgt]); y=np.log(Q2[tgt])
    for cs in (['tvol3'],['tvol3','spread'],['tvol3','chg6']):
        X=np.column_stack([np.ones(len(Q2))]+[np.log(Q2[c]) if c=='tvol3' else Q2[c] for c in cs]); b,*_=la.lstsq(X,y,rcond=None)
        print(tgt,cs,'R2',round(1-((y-X@b)**2).sum()/((y-y.mean())**2).sum(),3),np.round(b[1:],3))
print('\ncorrelation of votes (1=on):')
V=pd.DataFrame({'fci_ok':(P.fci<6).astype(float).where(P.fci.notna()),'trend_ok':1-P.trend_off,'credit_chg6':(P.chg6<=0).astype(float).where(P.chg6.notna()),'credit_ma12':(P.dev12<=0).astype(float).where(P.dev12.notna())})
print(V.corr().round(2)); print('time off:',(1-V.mean()).round(2).to_dict())
P.to_csv('research/credit_panel.csv')
