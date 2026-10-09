# r466: Sweep + Volume Imbalance, Entry an der Luecken-Kante, Stop hinter dem Docht, Ziel 1:5 (MNQ 1 Min, 2026, nur Auszaehlung, KEIN validierter Test)
# Aufruf aus dem Repo-Hauptordner: python3 backtest/nacht/r466_sweep_vi_1zu5.py
import pandas as pd, numpy as np
d=pd.read_parquet('backtest/daten/hist/m1_MNQ.parquet'); d['ts']=pd.to_datetime(d.t,unit='s',utc=True).dt.tz_convert('America/New_York'); d=d[d.ts>='2026-01-01'].sort_values('t').reset_index(drop=True)[['ts','o','h','l','c','sym']]
ny=pd.to_datetime(d.ts)
tod=ny.dt.hour*60+ny.dt.minute
rth=((tod>=570)&(tod<960)).values
o,h,l,c=d.o.values,d.h.values,d.l.values,d.c.values
sym=d.sym.values; tsec=((ny-pd.Timestamp('1970-01-01',tz='UTC')).dt.total_seconds()).astype('int64').values
n=len(d); L=R=5; TICK=0.25
rng=h-l; atr=pd.Series(rng).rolling(20).mean().values
def same(i,j): return sym[i]==sym[j] and tsec[j]-tsec[i]==60*(j-i)
trades=[]; busy_until=-1
for s in range(L+R+1,n-40):
    if not rth[s] or s<=busy_until: continue
    for side in (-1,1):   # -1: Hoch gesweept -> Short; +1: Tief gesweept -> Long
        # offene Pivots der letzten 120 Minuten
        lvl=None
        for p in range(s-R-1,max(s-120,L)-1,-1):
            if not same(p-L,s): break
            win=slice(p-L,p+R+1)
            if side==-1 and h[p]==h[win].max() and h[p]>max(h[p+1:s].max() if p+1<s else -1e9,0):
                lvl=h[p]; break
            if side==1 and l[p]==l[win].min() and l[p]<min(l[p+1:s].min() if p+1<s else 1e9,1e12):
                lvl=l[p]; break
        if lvl is None: continue
        swept = (h[s]>lvl and c[s]<lvl) if side==-1 else (l[s]<lvl and c[s]>lvl)
        if not swept: continue
        # starke Gegenbewegung mit Volume Imbalance (K1 ab Sweep-Kerze)
        for k in range(s+1,s+11):
            if not same(s,k) or not rth[k]: break
            bt1,bb1=max(o[k-1],c[k-1]),min(o[k-1],c[k-1]); bt2,bb2=max(o[k],c[k]),min(o[k],c[k])
            if side==-1: vi = bt2<bb1 and h[k]>=l[k-1]; z0,z1=bt2,bb1
            else:        vi = bb2>bt1 and l[k]<=h[k-1]; z0,z1=bt1,bb2
            strong = rng[k]>=1.5*atr[k-1] and ((c[k]<o[k]) if side==-1 else (c[k]>o[k]))
            if not (vi and z1-z0>=0.75 and strong): continue
            entry = z0 if side==-1 else z1          # Short: untere Kante, Long: obere Kante
            stop  = h[k-1]+TICK if side==-1 else l[k-1]-TICK
            risk=abs(stop-entry); tp=entry-5*risk if side==-1 else entry+5*risk
            fill=None; res=None; exit_i=None
            for j in range(k+1,min(k+31,n)):
                if not same(k,j) or tod[j]>=955: break
                if (side==-1 and l[j]<=tp) or (side==1 and h[j]>=tp): res='verpasst'; exit_i=j; break
                if (side==-1 and h[j]>=entry) or (side==1 and l[j]<=entry): fill=j; break
            if fill is not None:
                for j in range(fill,n):
                    if not same(fill,j) or tod[j]>=955:
                        res=((c[j-1]-entry)*side)/risk; exit_i=j-1; break
                    hit_sl = h[j]>=stop if side==-1 else l[j]<=stop
                    hit_tp = (l[j]<=tp if side==-1 else h[j]>=tp) and j>fill
                    if hit_sl: res=-1.0; exit_i=j; break
                    if hit_tp: res=5.0; exit_i=j; break
            trades.append(dict(s=s,k=k,side=side,lvl=lvl,z0=z0,z1=z1,entry=entry,stop=stop,tp=tp,risk=risk,fill=fill,res=res,exit=exit_i,ts=ny[s]))
            busy_until=(exit_i if exit_i is not None else k+30)
            break
        if s<=busy_until: break
t=pd.DataFrame(trades)
t.to_pickle('backtest/nacht/r466_trades.pkl')
f=t[t.fill.notna()]
r=pd.to_numeric(f.res)
print("Setups",len(t),"gefuellt",len(f),"verpasst/nicht gefuellt",len(t)-len(f))
print("Trefferquote 5R",round((r==5).mean()*100,1),"% | Verlust -1R",round((r==-1).mean()*100,1),"% | Rest (Sessionende)",round(((r!=5)&(r!=-1)).mean()*100,1),"%")
print("Summe R",round(r.sum(),1),"Mittel R",round(r.mean(),3),"Median Risiko Pkt",f.risk.median())
print(f.tail(8)[['ts','side','lvl','entry','stop','tp','risk','res']].to_string())
