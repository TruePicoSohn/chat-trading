# r970 (Diagnose): ORB-Gewichte 1,25/0,5 (EA-Standard) vs 1,0/0,5 (sicherer) vs 1,0/1,0 in ECHTER Reihenfolge (48 Starts x 24 Monate). Aufruf: cd backtest/nacht && python3 r970_gewicht_echt.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
ER = pd.read_parquet("r924_orb_er.parquet"); kad = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0); c = C[dt >= "2021-01-01"]
for hi, lo in ((1.25, 0.5), (1.0, 0.5), (1.0, 1.0)):
    wo = adaptiv_w(ER.R, ER.ER, hi, lo).reindex(Ro.index).fillna(1.0)
    x = (T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + kad)[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]]); az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0")
        E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E); q(f"r970 ORB {hi}/{lo}: echte 48 Starts: Verluste {int((E.verl > 0).sum())} | 24 M Median {E.summe.median():,.0f} $ | schlechtester {E.summe.min():,.0f} $")
open("r970_log.txt", "w").write("\n".join(LOG) + "\n")
# Zusatz: Kern-A-Gewichte in echter Reihenfolge (ORB fest 1,25/0,5)
wo = adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0); orb = (Ro * wo * 250).reindex(dt).fillna(0)
for hi, lo in ((1.25, 0.75), (1.5, 0.5), (1.0, 0.5), (1.0, 1.0)):
    wk2 = adaptiv_w(KA.R, KA.b, hi, lo); kd = ((wk2 - 1) * KA.R * 224).reindex(dt).fillna(0)
    x = (T.y + orb + l20 + kd)[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]]); az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0")
        E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E); q(f"r970 KA {hi}/{lo}: echte 48 Starts: Verluste {int((E.verl > 0).sum())} | 24 M Median {E.summe.median():,.0f} $ | schlechtester {E.summe.min():,.0f} $")
open("r970_log.txt", "w").write("\n".join(LOG) + "\n")
