# Runde 288: Wie bekommt man so OFT wie moeglich eine Auszahlung? MNQ-Sitzungsplan, Lucid 50K Flex (Regeln wie r285).
# k Konten (1/2/3/5/10), jedes startet versetzt (je ~1 Monat), danach laeuft jedes Konto durchgehend: Eval -> Funded -> Auszahlungen -> nach Platzen/5 Auszahlungen sofort neue Eval.
# Je 12-Monats-Fenster (Start alle 5 Handelstage 10/2021-09/2025): Zahl der Auszahlungen, Monate mit mind. 1 Auszahlung, laengste Luecke ohne Auszahlung, Netto nach Gebuehren.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r285.py").read().split("R = [pfad")[0])
MON = np.array([x[:7] for x in TAGE])
def konto_lauf(s, ende):
    aus = []; geb = 0.0; n = s
    while n < ende:
        r = pfad(n)
        if r is None: break
        geb += r["geb"]; aus += [(i, b) for i, b in r["aus"] if i < ende]
        if r["platzt"] is not None: n = r["platzt"] + 1
        elif r["aus"] and len(r["aus"]) >= 5: n = r["aus"][-1][0] + 1
        else: break
    return aus, geb
starts = [i for i in range(0, N, 5) if TAGE[i] <= "2025-09-30"]
print("Konten | Auszahlungen/Jahr | Monate mit Auszahlung (von 12) Median / 25 % schlechteste | laengste Luecke (Wochen) Median | Netto/Jahr Median (10 % schlechteste)")
for k in (1, 2, 3, 5, 10):
    A = []; M = []; G = []; NET = []
    for s in starts:
        ende = min(s + 252, N); alle = []; geb = 0.0
        for j in range(k):
            a, g = konto_lauf(s + 21 * j * (1 if k <= 5 else 0.5).__int__() if False else s + int(21 * j * (12 / max(k, 12) if k > 12 else 1) if k <= 12 else 0), ende); alle += a; geb += g
        A.append(len(alle)); M.append(len({MON[i] for i, _ in alle})); NET.append(sum(b for _, b in alle) - geb)
        tage = sorted({i for i, _ in alle}); pts = [s] + tage + [ende - 1]
        G.append(max((D[pts[q + 1]] - D[pts[q]]).days / 7 for q in range(len(pts) - 1)))
    print(f"  {k:2d}   | {np.median(A):4.0f} | {np.median(M):4.0f} / {np.percentile(M, 25):4.0f} | {np.median(G):5.1f} | {np.median(NET):8,.0f} $ ({np.percentile(NET, 10):8,.0f} $)")
