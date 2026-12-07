# r931 (Rechnung): ORB-Gewichte mit Pfad-Effizienz im FTMO-Plan - hart (nicht bestaetigt = 0) gegen weich. Kern-A A1 1,25/0,75 fest. Aufruf: cd backtest/nacht && python3 r931_orb_gewichte.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75); kad = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
for hi, lo in ((1.25, 0.5), (1.0, 0.5), (1.0, 0.0), (1.25, 0.0), (1.5, 0.0), (1.25, 0.25)):
    wo = adaptiv_w(ER.R, ER.ER, hi, lo).reindex(Ro.index).fillna(1.0)
    y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + kad; globals()["Y"] = y.rename("y")
    r = [f"ORB {hi}/{lo}: schlechtester Tag {(y + C)[dt >= '2021-01-01'].min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2023-12-31", "21-23"), ("2024-01-01", "2026-12-31", "24-26"), ("2021-01-01", "2026-12-31", "21-26")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
open("r931_log.txt", "w").write("\n".join(LOG) + "\n")
