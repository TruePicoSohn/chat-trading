# r903c (Rechnung): empfohlene Variante (ORB EFF 1,25/0,5 + Kern-A A1 1,25/0,75) vs ohne Filter - Auszahlung Jahr 1/2, erste Auszahlung, schlechtester Tag. Aufruf: cd backtest/nacht && python3 r903c_empfehlung.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")])
for nm, art, hi, lo in (("ohne Filter", "-", 1.0, 1.0), ("NEU: ORB EFF 1,25/0,5 + Kern-A 1,25/0,75", "EFF", 1.25, 0.5)):
    wo, wk = w_orb(art, hi, lo), (adaptiv_w(KA.R, KA.b, 1.25, 0.75) if art != "-" else pd.Series(1.0, index=KA.index))
    y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0); globals()["Y"] = y.rename("y")
    q(f"\n{nm} | schlechtester Tag 2021-26 inkl. Uebernacht {(y + C)[dt >= '2021-01-01'].min():+,.0f} $")
    for von, bis, zn in (("2021-01-01", "2026-12-31", "NORMAL 21-26"), ("2025-01-01", "2026-12-31", "STARK 25-26")):
        E = lauf(von, bis, "C0", n=1500)
        q(f"  {zn}: Jahr 1 {E.j1.median():5,.0f} | Jahr 2 {E.j2.median():6,.0f} | Schnitt 4 J. {E.summe.median() / 48:6,.0f} $/Mon | 1. Auszahlung Monat {E.erste.median():.0f} | Konto verloren {(E.verl > 0).mean():3.0%} | 10.000 $/Mon im Schnitt erreicht: {(E.summe / 48 >= 10000).mean():.0%} der Pfade")
open("r903c_log.txt", "w").write("\n".join(LOG) + "\n")
