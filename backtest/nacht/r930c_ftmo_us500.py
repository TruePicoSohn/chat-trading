# r930c (Rechnung): FTMO-Wirkung, wenn US500-ORB + leichte Eroeffnung (r930, nur ER5-Tage) zum Plan kommt (EA-Endfassung ohne KB-Filter). Aufruf: cd backtest/nacht && python3 r930c_ftmo_us500.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
basis = T.y + (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
spx = pd.read_parquet("r930b_orb_er.parquet")["SPXUSD"].dropna()
for risk in (0.0, 0.10, 0.15, 0.25):
    y = basis + (spx * risk * 1000).reindex(dt).fillna(0); globals()["Y"] = y.rename("y")
    r = [f"US500-ORB {risk:.2f} %: schlechtester Tag {(y + C)[dt >= '2021-01-01'].min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
open("r930c_log.txt", "w").write("\n".join(LOG) + "\n")
