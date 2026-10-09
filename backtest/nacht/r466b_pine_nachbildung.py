# r466b: Bar-fuer-Bar-Nachbildung der Pine-Logik (pine/mnq-sweep-volume-imbalance-1zu5.pine), Abgleich mit r466
# Aufruf nach r466 aus dem Repo-Hauptordner: python3 backtest/nacht/r466b_pine_nachbildung.py
# Bar-fuer-Bar-Nachbildung der Setup-Erkennung aus mnq-sweep-volume-imbalance-1zu5.pine
import pandas as pd, numpy as np
d=pd.read_parquet('backtest/daten/hist/m1_MNQ.parquet'); d['ts']=pd.to_datetime(d.t,unit='s',utc=True).dt.tz_convert('America/New_York'); d=d[d.ts>='2026-01-01'].sort_values('t').reset_index(drop=True)[['ts','o','h','l','c','sym']]
ny=pd.to_datetime(d.ts); tod=(ny.dt.hour*60+ny.dt.minute).values
o,h,l,c=d.o.values,d.h.values,d.l.values,d.c.values
n=len(d); P=5; AGE=120; WIN=10; VIMIN=0.75; K=1.5; VALID=30; RR=5; TICK=0.25
rng=h-l; avg=pd.Series(rng).rolling(20).mean().shift(1).values
inS=(tod>=570)&(tod<960); flatNow=(tod<1080)&(tod+1>=955); setupOk=inS&(tod+1<955)
phL=[];phB=[];plL=[];plB=[]
state=0; swH=None; swL=None; out=[]
cur=None
for i in range(n):
    # Liquiditaet Stand Vorkerze
    liqH=liqHB=liqL=liqLB=None
    if phL and phB[-1]>=i-AGE: liqH,liqHB=phL[-1],phB[-1]
    if plL and plB[-1]>=i-AGE: liqL,liqLB=plL[-1],plB[-1]
    sweepH= liqH is not None and h[i]>liqH and c[i]<liqH
    sweepL= liqL is not None and l[i]<liqL and c[i]>liqL
    while phL and phL[-1]<=h[i]: phL.pop(); phB.pop()
    while plL and plL[-1]>=l[i]: plL.pop(); plB.pop()
    if i>=2*P:
        hw=h[i-2*P:i+1].max(); hr=h[i-P+1:i+1].max(); lw=l[i-2*P:i+1].min(); lr=l[i-P+1:i+1].min()
        if h[i-P]>=hw and h[i-P]>hr: phL.append(h[i-P]); phB.append(i-P)
        if l[i-P]<=lw and l[i-P]<lr: plL.append(l[i-P]); plB.append(i-P)
    freed=False
    # Order-Simulation (einfach: Fill bei Beruehrung, Stop vor Ziel in derselben Kerze)
    if state==1:
        e,st,tp,sd,sb=cur
        if (sd==-1 and l[i]<=tp) or (sd==1 and h[i]>=tp):   # wie Python-Auszaehlung: Ziel vor Fill pruefen
            out.append((sb,'verworfen')); state=0; freed=True
        elif (sd==-1 and h[i]>=e) or (sd==1 and l[i]<=e):
            state=2; cur=(e,st,tp,sd,sb); fillbar=i
            if (sd==-1 and h[i]>=st) or (sd==1 and l[i]<=st): out.append((sb,-1.0)); state=0; freed=True
        elif i>=sb+VALID or flatNow[i]:
            out.append((sb,'nicht gefuellt')); state=0; freed=True
    elif state==2:
        e,st,tp,sd,sb=cur
        if (sd==-1 and h[i]>=st) or (sd==1 and l[i]<=st): out.append((sb,-1.0)); state=0; freed=True
        elif (sd==-1 and l[i]<=tp) or (sd==1 and h[i]>=tp): out.append((sb,5.0)); state=0; freed=True
        elif flatNow[i]: out.append((sb,((c[i]-e)*sd)/abs(st-e))); state=0; freed=True
    bt1,bb1=max(o[i-1],c[i-1]),min(o[i-1],c[i-1]); bt2,bb2=max(o[i],c[i]),min(o[i],c[i])
    big=(not np.isnan(avg[i])) and rng[i]>=K*avg[i]
    viDn= bt2<bb1 and h[i]>=l[i-1] and bb1-bt2>=VIMIN and c[i]<o[i] and big
    viUp= bb2>bt1 and l[i]<=h[i-1] and bb2-bt1>=VIMIN and c[i]>o[i] and big
    sS= state==0 and not freed and setupOk[i] and swH is not None and i-1>=swH and i-swH<=WIN and viDn
    sL= state==0 and not freed and setupOk[i] and swL is not None and i-1>=swL and i-swL<=WIN and viUp and not sS
    if sS or sL:
        sd=-1 if sS else 1
        e=bt2 if sd==-1 else bb2; st=h[i-1]+TICK if sd==-1 else l[i-1]-TICK; rk=abs(st-e); tp=e+sd*RR*rk
        cur=(e,st,tp,sd,i); state=1
    if freed: swH=None; swL=None
    if state==0 and not freed and inS[i]:
        if sweepH: swH=i
        if sweepL: swL=i
r=pd.DataFrame(out,columns=['k','res'])
t=pd.read_pickle('backtest/nacht/r466_trades.pkl')
print("Pine-Nachbildung: Setups",len(r),"| Python-Auszaehlung: Setups",len(t))
a=set(r.k); b=set(t.k)
print("gleiche Setup-Kerzen:",len(a&b),"nur Pine:",len(a-b),"nur Auszaehlung:",len(b-a))
f=r[r.res.apply(lambda x: isinstance(x,float))]
rr_=f.res.astype(float)
print("ausgeloest",len(f),"| +5R",(rr_==5).sum(),"-1R",(rr_==-1).sum(),"Rest",((rr_!=5)&(rr_!=-1)).sum(),"| Summe R",round(rr_.sum(),1))
print("Abweichungen:"); 
for k in sorted((a-b)|(b-a))[:10]:
    print(k, ny[k], 'Pine' if k in a else 'Auszaehlung')
