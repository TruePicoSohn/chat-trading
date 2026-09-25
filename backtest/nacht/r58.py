# Runde 58: Gewinner der Auswahl 2025 (r56x) - Prop-Kette 2025-09/2026 (Konto platzt -> naechstes Eval), einzeln und kombiniert
import sys, numpy as np, pandas as pd; sys.path.insert(0, ".")
src = open("nacht/r56b.py").read(); exec(src[:src.index("KAND = ")])
K = {"MNQ 15m short (Koerper>=1ATR, 0,57R)": ("MNQ", 15, 3, False, 0, 1440, 1.0, "K", -1, 0.57),
     "MNQ 15m beide (Spanne>=2ATR, 1,5R)": ("MNQ", 15, 3, False, 0, 1440, 2.0, "S", 0, 1.5),
     "Gold 15m long (Hoch/Tief, 0,75R)": ("MGC", 15, 3, True, 0, 1440, 0, "", 1, 0.75),
     "Gold 1m 09:30-11:30 (Koerper>=1ATR, 0,57R)": ("MGC", 1, 1, False, 570, 690, 1.0, "K", 0, 0.57)}
T = {}
for nm, a in K.items():
    tr = trades(*a); tr = tr[tr.datum >= "2025-01-01"]; T[nm] = tr
    print(nm, "| Trades", len(tr), "| WR", round((tr.R > 0).mean(), 2), "| PF", round(scalp.pf(tr.R.to_numpy()), 2),
          "| R je Monat", tr.groupby(tr.datum.dt.to_period("M")).R.sum().round(1).tolist(), flush=True)
def kette(tag, firma):
    kons = 0.30 if firma == "MFFU" else 0.50; ev = 0; best_ = 0; zahl = 0; aus = 0.0; v = list(tag.items()); i = 0; bestanden = 0
    while i < len(v):
        ev += 1; bal = hoch = best = 0.0; ok = None
        while i < len(v):
            dt, p = v[i]; i += 1; bal += p; best = max(best, p); hoch = max(hoch, bal)
            if bal <= min(hoch - 2000, 0): ok = False; break
            if bal >= 3000 and best <= kons * bal: ok = True; break
        if not ok: continue
        bestanden += 1; bal = hoch = 0.0; tage = 0
        while i < len(v):
            dt, p = v[i]; i += 1; bal += p; hoch = max(hoch, bal); tage += p >= 150
            if bal <= min(hoch - 2000, 0): break
            if firma == "Lucid":
                if tage >= 5 and bal >= 500: b = min(0.5 * bal, 2000); aus += 0.9 * b; zahl += 1; bal -= b; hoch = min(hoch, bal); tage = 0
            elif bal - 2100 >= 500: aus += 0.9 * (bal - 2100); zahl += 1; bal = 2100
    return ev, bestanden, zahl, aus
rows = []
paket = {**{k: [k] for k in T}, "Paket: MNQ short + Gold long": [list(T)[0], list(T)[2]], "Paket: alle 4": list(T)}
for pn, teile in paket.items():
    for risk in (200, 300, 400):
        tag = pd.concat([T[t].assign(usd=T[t].R * risk)[["datum", "usd"]] for t in teile]).groupby("datum").usd.sum()
        for firma in ("Lucid", "MFFU"):
            ev, be, za, au = kette(tag, firma)
            rows.append(dict(strategie=pn, risiko=risk, firma=firma, gewinn_ohne_konto=round(tag.sum()), evals=ev, bestanden=be, payouts=za, ausgezahlt=round(au)))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100); print(pd.DataFrame(rows).to_string(index=False))
