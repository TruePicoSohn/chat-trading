# r896 (Rechnung): FTMO-Wirkung des adaptiven Vor-Eroeffnungs-Filters auf ORB (0,25 %) und Kern-A (0,56 %), EIN 100K-Konto, Plan ohne BTC-TREND.
# Aufruf: cd backtest/nacht && python3 r896_ftmo_wirkung.py
import glob, zipfile, numpy as np, pandas as pd
s9 = open("r869c_risiko.py").read(); exec(s9[:s9.index("V = [")]); LOG.clear()                    # T, orb (th0.1), l20, C, dt, konto/lauf (C0)
s91 = open("r891_adaptiv.py").read(); exec(s91[s91.index("X = pd.read_parquet"):s91.index("src = open")]); exec(s91[s91.index("def adaptiv"):s91.index("for nm, best")])
# ORB th 0.05 (r866) + Gewichte (NQ 09:00-09:30, N 250)
Ro = O.R; wo = pd.Series(adaptiv(Ro, A1.fillna(False).astype(bool)), index=Ro.index)
c944 = K.c[mi == 584]; c944.index = c944.index.normalize(); N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna()
KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA["b"] = np.sign((o930 - o900).reindex(KA.index)) == KA.d; KA = KA.dropna(); KA = KA[KA.d != 0]
wk = pd.Series(adaptiv(KA.R, KA.b), index=KA.index)
orb05 = (Ro * 250).reindex(dt).fillna(0); orb05w = (Ro * wo * 250).reindex(dt).fillna(0); ka_delta = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
basis = T.y + orb05 + l20; neu = T.y + orb05w + l20 + ka_delta
for nm, y in (("Basis (ORB th0,05 ohne Filter)", basis), ("mit adaptivem Filter ORB + Kern-A", neu)):
    globals()["Y"] = y.rename("y"); x = y[y.index >= "2021-01-01"]; e = x.cumsum()
    q(f"\n{nm}: {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Monat je 100K | groesster Rueckgang {(e - e.cummax()).min():+,.0f}")
    for von, bis, zn in (("2021-01-01", "2026-12-31", "NORMAL 21-26"), ("2025-01-01", "2026-12-31", "STARK 25-26")):
        E = lauf(von, bis, "C0", n=1500)
        q(f"  {zn}: Auszahlung J1 {E.j1.median():5,.0f} J2 {E.j2.median():6,.0f} $/Mon | 4 J. {E.summe.median() / 48:6,.0f} $/Mon | 1. Auszahlung Monat {E.erste.median():.0f} | Konto verloren {(E.verl > 0).mean():4.0%}")
q(f"\n  Filter-Beitrag 2021-26: ORB {((orb05w - orb05)[dt >= '2021-01-01']).groupby(dt[dt >= '2021-01-01'].to_period('M')).sum().mean():+,.0f} $/Monat, Kern-A {ka_delta[dt >= '2021-01-01'].groupby(dt[dt >= '2021-01-01'].to_period('M')).sum().mean():+,.0f} $/Monat")
open("r896_log.txt", "w").write("\n".join(LOG) + "\n")
