# r964 (Diagnose): FTMO-Plan (EA-Endfassung) mit hoeheren ORB-Kosten zur Eroeffnung: +0,01 % / +0,02 % je Runde (~ +0,086 / +0,172 R je ORB-Trade, r963). Bootstrap + echte Reihenfolge.
# Aufruf: cd backtest/nacht && python3 r964_ftmo_kosten.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
ER = pd.read_parquet("r924_orb_er.parquet"); wo = adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0)
kad = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
for extra in (0.0, 0.086, 0.172):
    Yk = (T.y + ((Ro - extra) * wo * 250).reindex(dt).fillna(0) + l20 + kad).rename("y"); globals()["Y"] = Yk
    B = lauf("2021-01-01", "2026-12-31", "C0", n=1500)
    x = Yk[dt >= "2021-01-01"]; c = C[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]]); az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0")
        E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E)
    q(f"r964 ORB-Zusatzkosten {extra:.3f} R/Trade: Bootstrap {B.summe.median() / 48:,.0f} $/Mon, Verlust {(B.verl > 0).mean():.0%} | echt 48 Starts: Verluste {int((E.verl > 0).sum())}, 24 M Median {E.summe.median():,.0f} $")
open("r964_log.txt", "w").write("\n".join(LOG) + "\n")
