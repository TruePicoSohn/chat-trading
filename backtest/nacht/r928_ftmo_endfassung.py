# r928 (Rechnung): FTMO-Erwartung der EA-Endfassung: ORB x Pfad-Effizienz 1,25/0,5 + Kern A x Vor-Eroeffnung 1,25/0,75 + Kern B (ab 09:35) x Pfad-Effizienz 1,25/0,75.
# Kern B: 560 $ je R (0,56 % von 100K, R = Stop 0,3 ATR wie im EA). Aufruf: cd backtest/nacht && python3 r928_ftmo_endfassung.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
wo = adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0)
KB = pd.read_parquet("r905_kb_fut.parquet")[["R", "t"]]
mi_ = np.asarray(mi); tag_ = K.index.normalize()
s = (mi_ >= 570) & (mi_ < 575); W5 = K[s].copy(); W5["tg"] = tag_[s]; W5["mi"] = mi_[s]
W5["schritt"] = np.where(W5.mi == 570, (W5.c - W5.o).abs(), W5.groupby("tg").c.diff().abs())
g = W5.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 4) & (g.weg > 0)]
er5 = (g.c - g.o).abs() / g.weg; er5r = er5 / er5.rolling(20, min_periods=15).mean().shift(1)
KBs = KB[(KB.t >= 575) & er5r.reindex(KB.index).notna()]; wb = adaptiv_w(KBs.R, (er5r.reindex(KBs.index) > 1), 1.25, 0.75)
kb_delta = ((wb - 1) * KBs.R * 560).reindex(dt).fillna(0)
for nm, extra in (("ohne Filter", None), ("ORB+KA (r924c)", 0), ("ORB+KA+KB (EA-Endfassung)", 1)):
    if extra is None: y = T.y + (Ro * 250).reindex(dt).fillna(0) + l20
    else: y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0) + (kb_delta if extra else 0)
    globals()["Y"] = y.rename("y"); r = [f"{nm}: schlechtester Tag {(y + C)[dt >= '2021-01-01'].min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: J1 {E.j1.median():,.0f} J2 {E.j2.median():,.0f} | 4 J. {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}, >=10k {(E.summe / 48 >= 10000).mean():.0%}")
    q(" | ".join(r))
q(f"  Kern-B-Filter-Beitrag 2021-26: {kb_delta[dt >= '2021-01-01'].groupby(dt[dt >= '2021-01-01'].to_period('M')).sum().mean():+,.0f} $/Monat")
open("r928_log.txt", "w").write("\n".join(LOG) + "\n")
