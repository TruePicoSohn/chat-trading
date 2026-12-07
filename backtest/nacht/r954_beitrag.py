# r954 (Diagnose): Beitrag jedes Bots zum FTMO-Konto - Plan ohne jeweils einen Bot (Monats-Bootstrap 2021-26 + echte Reihenfolge 48 Starts). Aufruf: cd backtest/nacht && python3 r954_beitrag.py
import numpy as np, pandas as pd
s29 = open("r929_gewichtung.py").read(); exec(s29[:s29.index("GIT = list")])
s9 = open("r869c_risiko.py").read(); exec(s9[s9.index("def konto"):s9.index("def lauf")])
def echt():
    x = Y[dt >= "2021-01-01"]; c = C[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]]); az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0")
        E.append(dict(summe=sum(b for _, b in az), verl=verl))
    return pd.DataFrame(E)
for nm, w in (("alle", (1, 1, 1, 1, 1)), ("ohne Nasdaq-EA", (0, 1, 1, 1, 1)), ("ohne Gold", (1, 0, 1, 1, 1)), ("ohne BTC", (1, 1, 0, 1, 1)), ("ohne USDJPY", (1, 1, 1, 0, 1)), ("ohne ORB", (1, 1, 1, 1, 0))):
    setze(*w); Bs = lauf("2021-01-01", "2026-12-31", "C0", n=1500); E = echt()
    q(f"r954 {nm:15s}: Bootstrap {Bs.summe.median() / 48:6,.0f} $/Mon, Verlust {(Bs.verl > 0).mean():3.0%} | echt 48 Starts: Verluste {int((E.verl > 0).sum())}, 24 M Median {E.summe.median():8,.0f} $")
open("r954_log.txt", "w").write("\n".join(LOG) + "\n")
