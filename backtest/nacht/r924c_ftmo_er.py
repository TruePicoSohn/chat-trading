# r924c (Rechnung): FTMO-Wirkung mit Pfad-Effizienz statt EFF fuer den ORB (1,25/0,5), Kern-A A1 1,25/0,75. Aufruf: cd backtest/nacht && python3 r924c_ftmo_er.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
for nm, wo in (("EFF (Volumen)", w_orb("EFF", 1.25, 0.5)), ("Pfad-Effizienz (ohne Volumen)", adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0))):
    y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0); globals()["Y"] = y.rename("y")
    r = [f"ORB {nm}: schlechtester Tag {(y + C)[dt >= '2021-01-01'].min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: J1 {E.j1.median():,.0f} J2 {E.j2.median():,.0f} | 4 J. {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
open("r924c_log.txt", "w").write("\n".join(LOG) + "\n")
