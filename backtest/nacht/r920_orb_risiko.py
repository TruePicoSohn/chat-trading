# r920 (Rechnung): ORB-Grundrisiko mit EFF-Filter erhoehen? 0,25 / 0,30 / 0,35 % (EFF 1,25/0,5, Kern-A 1,25/0,75), alle Bots ohne TREND, 1 FTMO-Konto 100K.
# Aufruf: cd backtest/nacht && python3 r920_orb_risiko.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
wo, wk = w_orb("EFF", 1.25, 0.5), adaptiv_w(KA.R, KA.b, 1.25, 0.75)
for risk in (0.25, 0.30, 0.35):
    usd = 250 * risk / 0.25
    y = T.y + (Ro * wo * usd).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0); globals()["Y"] = y.rename("y")
    r = [f"ORB {risk:.2f} %: schlechtester Tag {(y + C)[dt >= '2021-01-01'].min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}, >=10k {(E.summe / 48 >= 10000).mean():.0%}")
    q(" | ".join(r))
open("r920_log.txt", "w").write("\n".join(LOG) + "\n")
