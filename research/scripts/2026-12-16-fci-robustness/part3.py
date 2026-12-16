exec(open('research/part2.py').read().split("rows=[]")[0])
# MA8 failure: worst stretch
for n in (8,10):
    rt,pt=bt(trend(n)); eq=(1+rt[mask]).cumprod(); ddn=eq/eq.cummax()-1
    t=ddn.idxmin(); pk=eq.loc[:t].idxmax(); print(f'MA{n} worst DD {ddn.min():.2f} peak {pk.date()} trough {t.date()} switches in window', int((pt.loc[pk:t].diff().abs()>0).sum()))
# monthly sign flips in 2000-2002 for each MA
for n in (6,8,10,12):
    rt,pt=bt(trend(n)); w=slice('2000-01','2003-06')
    print(f'MA{n} 2000-03..2003-06 return {(1+rt[w]).prod()-1:.2f}, switches {int((pt[w].diff().abs()>0).sum())}')
# Ensemble trend
ens=sum(trend(n) for n in (6,8,10,12))/4
for name,sig in [('trend MA10',trend(10)),('trend ensemble 6-12',ens),('AND MA10 th6',fciok(6,3)*trend(10)),('AND ensemble th6',fciok(6,3)*ens),
                 ('graduated MA10 th6',0.5*fciok(6,3)+0.5*trend(10)),('graduated ens th6',0.5*fciok(6,3)+0.5*ens),
                 ('floor50: 50% core + 50% AND',0.5+0.5*fciok(6,3)*trend(10)),('floor50: 50% core + 50% trend',0.5+0.5*trend(10))]:
    rr,pp=bt(sig); print(f'{name:32s}', {k:round(v,3) for k,v in stats(rr,pp,mask).items()})
# FCI veto months: trend on, FCI>=6
v=(trend(10).shift(1)==1)&(fciok(6,3).shift(1)==0)&mask
nv=(trend(10).shift(1)==1)&(fciok(6,3).shift(1)==1)&mask
print(f'\nVeto months (trend on, FCI>=6): n={v.sum()}, NDX mean {r[v].mean()*12:.1%}/yr, vol {r[v].std()*12**.5:.1%}, T-bill {cash[v].mean()*12:.1%}')
print(f'Trend-on, FCI ok:            n={nv.sum()}, NDX mean {r[nv].mean()*12:.1%}/yr, vol {r[nv].std()*12**.5:.1%}')
# veto episodes
ep=(v!=v.shift()).cumsum()[v]; 
print('veto episodes:',ep.nunique())
for k,g in ep.groupby(ep):
    idx=g.index; print(f'  {idx[0]:%Y-%m}..{idx[-1]:%Y-%m} ({len(idx)}m): NDX {(1+r[idx]).prod()-1:+.0%}, cash {(1+cash[idx]).prod()-1:+.0%}')
# Block bootstrap: AND vs trend-only (MA10, th6)
ra,_=bt(fciok(6,3)*trend(10)); rt,_=bt(trend(10))
A=ra[mask].values; B=rt[mask].values; C=cash[mask].values; n=len(A); rng=np.random.default_rng(1); L=24
def sh(x,c): return (x-c).mean()/x.std()*12**.5
ds=[];dc=[]
for _ in range(5000):
    st=rng.integers(0,n-L,size=n//L+1); idx=np.concatenate([np.arange(s,s+L) for s in st])[:n]
    ds.append(sh(A[idx],C[idx])-sh(B[idx],C[idx])); dc.append((A[idx].mean()-B[idx].mean())*12)
ds=np.array(ds); dc=np.array(dc)
print(f'\nBootstrap (24m blocks) AND minus trend-only: dSharpe median {np.median(ds):.3f}, 90% CI [{np.percentile(ds,5):.3f},{np.percentile(ds,95):.3f}], P(dSharpe>0)={(ds>0).mean():.0%}; dMeanRet/yr median {np.median(dc):.2%}')
# Random-veto test: same number of veto months, random placement among trend-on months
on=((trend(10).shift(1)==1)&mask)
onidx=np.where(on.values)[0]; k=v.sum(); base=rt[mask]
res=[]
for _ in range(3000):
    pick=rng.choice(onidx,size=k,replace=False); rr=rt.values.copy(); rr[pick]=cash.values[pick]-0.0  # ignore extra cost
    x=pd.Series(rr,index=rt.index)[mask]; res.append(sh(x.values,cash[mask].values))
res=np.array(res); actual=sh(ra[mask].values,C)
print(f'Random-veto test: actual AND Sharpe {actual:.3f} vs random vetoes median {np.median(res):.3f}, percentile of actual {(res<actual).mean():.0%}')
