# r949 (Gegenprobe zu r903/r924c in echter Reihenfolge): Plan ohne Filter vs EA-Endfassung (ORB Pfad-Effizienz 1,25/0,5 + Kern-A 1,25/0,75) vs EFF-Option, 48 rollende 24-Monats-Starts ab 2021.
# Aufruf: cd backtest/nacht && python3 r949_filter_rollend.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
Y_end = Y.copy(); Y_ohne = (T.y + (Ro * 250).reindex(dt).fillna(0) + l20).rename("y")
Y_eff = (T.y + (Ro * w_orb("EFF", 1.25, 0.5) * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)).rename("y")
c = C[dt >= "2021-01-01"]
for nm, yy in (("ohne Filter", Y_ohne), ("EA-Endfassung (Pfad-Eff.)", Y_end), ("EFF-Option", Y_eff)):
    x = yy[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]])
        az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0"); a = np.array([b for _, b in az]); E.append(dict(summe=a.sum(), verl=verl))
    E = pd.DataFrame(E)
    q(f"r949 {nm:26s}: Starts mit Verlust {(E.verl > 0).mean():.0%} ({int((E.verl > 0).sum())}/48) | Auszahlung 24 M Median {E.summe.median():,.0f} $ ({E.summe.median() / 24:,.0f} $/Mon) | schlechtester {E.summe.min():,.0f} $ | bester {E.summe.max():,.0f} $")
open("r949_log.txt", "w").write("\n".join(LOG) + "\n")
