# Runde 204b: gewaehlte Kombi P2 B1 C2 - "aufstocken erlaubt" (r204) vs. "nur eine Position gleichzeitig" (einfacher/sicherer fuer TradersPost),
# ausserdem Flat 16:00 fuer alle (B/C wurden bis 16:10 getestet).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r204.py").read().split("rows = []\nfor kP")[0])
def konto2(k, modus):
    p = dict.fromkeys(TAGE, 0.0); tief = dict.fromkeys(TAGE, 0.0); n_ = 0
    for dt, g in TR[TR.s.isin([s for s, n in k.items() if n > 0])].groupby("dt"):
        offen = []
        for r in g.itertuples():
            offen = [o for o in offen if o[1] > r.ein]
            if modus == "eine" and offen: continue
            if any(o[0] != r.dr for o in offen): continue
            offen.append((r.dr, r.aus)); p[dt] += r.usd * k[r.s]; tief[dt] -= r.mae * k[r.s]; n_ += 1
    return np.array([p[t] for t in TAGE]), np.array([tief[t] for t in TAGE]), n_
for name, k in (("ORB Pro allein 2", dict(P=2, B=0, C=0, M=0)), ("P2 B1 C2", dict(P=2, B=1, C=2, M=0)), ("P2 B1 C1", dict(P=2, B=1, C=1, M=0))):
    for modus in ("aufstocken", "eine"):
        p, tief, n_ = konto2(k, modus); L = lucid(p, tief, starts)
        a, b = p[lern], p[test]
        print(f"{name:18s} {modus:10s} Trades {n_:4d} | 2021-25 PF {pf(a[a != 0]):.2f} Summe {a.sum():+8,.0f} | 2026 PF {pf(b[b != 0]):.2f} Summe {b.sum():+7,.0f} | "
              f"Lucid: Eval {L['Eval_bestanden']:.0%} in {L['Tage_bis_Eval']:.0f} T, Auszahlung/Versuch {L['Auszahlung_je_Versuch']:,.0f} $, Funded geplatzt {L['Funded_geplatzt']:.0%}")
