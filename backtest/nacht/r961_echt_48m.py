# r961 (Diagnose, Nutzerziel 10.000 $/Monat): EA-Endfassung in ECHTER Reihenfolge ueber 48 Monate (rollende Starts 01/2021-11/2022), Auszahlung je Jahr 1-4.
# Aufruf: cd backtest/nacht && python3 r961_echt_48m.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
x = Y[dt >= "2021-01-01"]; c = C[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
for k in range(len(ms) - 48 + 1):
    sel = (mon >= ms[k]) & (mon < ms[k] + 48); mo = np.array([(p - ms[k]).n for p in mon[sel]])
    az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0"); a = np.array([b for _, b in az]); am = np.array([m for m, _ in az])
    E.append(dict(start=str(ms[k]), verl=verl, **{f"j{i + 1}": a[(am >= 12 * i) & (am < 12 * (i + 1))].sum() / 12 for i in range(4)}, summe=a.sum() / 48))
E = pd.DataFrame(E)
q(f"r961 - echte Reihenfolge, 48 Monate, {len(E)} Starts (01/2021 - {E.start.iloc[-1]}), Konten mit Verlust: {int((E.verl > 0).sum())}")
q(f"  $/Monat Median: Jahr 1 {E.j1.median():,.0f} | Jahr 2 {E.j2.median():,.0f} | Jahr 3 {E.j3.median():,.0f} | Jahr 4 {E.j4.median():,.0f} | Schnitt {E.summe.median():,.0f}")
q(f"  Jahr 4 >= 10.000 $/Monat in {(E.j4 >= 10000).mean():.0%} der Starts | schlechtester Start Schnitt {E.summe.min():,.0f} $/Mon, bester {E.summe.max():,.0f}")
open("r961_log.txt", "w").write("\n".join(LOG) + "\n")
