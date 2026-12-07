# r971 (Diagnose, optionaler 5. EA): Yen-Kreuze (EURJPY/CHFJPY/CADJPY, Tokio-Fixing Monatsletzter) zur EA-Endfassung - Bootstrap + echte Reihenfolge.
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r971_yen_kreuze.py
import glob, numpy as np, pandas as pd
s34 = open("r834_yen_korb.py").read(); exec(s34[:s34.index("basis = nas + rest")]); XY = dict(X)
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")]); LOG.clear()
Yb = Y.copy(); c = C[dt >= "2021-01-01"]
for nm, r in (("EA-Endfassung (4 EAs)", 0.0), ("+ Yen-Kreuze je 0,5 %", 0.5), ("+ Yen-Kreuze je 0,75 %", 0.75)):
    globals()["Y"] = (Yb + (sum(XY.values()) * r).reindex(dt).fillna(0)).rename("y"); B_ = lauf("2021-01-01", "2026-12-31", "C0", n=1500)
    x = Y[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]]); az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0")
        E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E)
    q(f"r971 {nm:24s}: Bootstrap {B_.summe.median() / 48:,.0f} $/Mon, Verlust {(B_.verl > 0).mean():.0%} | echt 48 Starts: Verluste {int((E.verl > 0).sum())}, 24 M Median {E.summe.median():,.0f} $ | schlechtester Tag {(Y + C)[dt >= '2021-01-01'].min():+,.0f}")
open("r971_log.txt", "w").write("\n".join(LOG) + "\n")
