# Wo gibt es auf 1-Minuten-Ebene ueberhaupt Vorhersagbarkeit? (MGC, 5 Jahre)
import numpy as np, pandas as pd, markt
m = __import__("sys").argv[1] if len(__import__("sys").argv)>1 else "MGC"
tick, pv = markt.SPEC[m]
d = markt.lade(m)
c = d.c.to_numpy(); tag = d.tag.to_numpy(); nm = d.nymin.to_numpy()
rng = (d.h-d.l).to_numpy()
atr = pd.Series(rng).rolling(30).mean().to_numpy()
volr = (d.v / d.v.rolling(30).mean()).to_numpy()
def fwd(k):
    f = np.full(len(c), np.nan); f[:-k] = c[k:] - c[:-k]
    same = np.zeros(len(c),bool); same[:-k] = tag[k:]==tag[:-k]; f[~same]=np.nan; return f
def back(k):
    b = np.full(len(c), np.nan); b[k:] = c[k:] - c[:-k]
    same = np.zeros(len(c),bool); same[k:] = tag[k:]==tag[:-k]; b[~same]=np.nan; return b
kosten = (2*tick*pv + 1.24)/pv   # Punkte je Round-Trip
print(m, "Kosten in Punkten:", round(kosten,3), " median 1m-Range:", np.nanmedian(rng))
zone = pd.cut(nm, [-1, 3*60, 8*60+20, 9*60+30, 11*60+30, 14*60, 16*60+10, 18*60, 24*60],
              labels=["18-03","03-0820","0820-0930","0930-1130","1130-14","14-1610","1610-18","18-24"])
yr = pd.to_datetime(d.t, unit="s").dt.year.to_numpy()
rows=[]
for kb in (1,5,15):
    b = back(kb)/atr
    for kf in (5,15,30):
        f = fwd(kf)
        for z in zone.categories:
            msk = (zone==z)&np.isfinite(b)&np.isfinite(f)
            for schw, lab in ((2, "stark"),):
                s = msk & (np.abs(b)>schw)
                if s.sum()<300: continue
                # Folge-Bewegung in Richtung der Vergangenheit, in Punkten, minus Kosten
                g = np.sign(b[s])*f[s]
                rows.append(dict(zurueck=kb, vor=kf, zone=z, n=s.sum(), mittel=g.mean(), netto=g.mean()-kosten,
                                 t=g.mean()/g.std()*np.sqrt(s.sum()),
                                 fr=np.mean(g[yr[s]<2024]), sp=np.mean(g[yr[s]>=2024])))
e = pd.DataFrame(rows)
pd.set_option("display.width",200)
print(e.sort_values("t").to_string(float_format=lambda x:f"{x:.3f}"))
