# Runde 336: Mehrere Lucid-50K-Flex-Konten (wie r288) - Funded VOLL (L2 P2 ...) vs. Funded KLEIN (L1 P1 C1 B1 W1 N1 I1). Eval immer voller Plan.
# Je 12-Monats-Fenster (Start alle 5 Handelstage bis 09/2025): Auszahlungen/Jahr, Monate mit Auszahlung, laengste Luecke, Netto nach Gebuehren.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r325b.py").read(); exec(src.split("rows = []")[0])          # ARR (Funded-Varianten), PV/TV, pfad3, TAGE, D, N
MON = np.array([x[:7] for x in TAGE])
def konto_lauf(s, ende, fund):
    aus = []; geb = 0.0; n = s
    while n < ende:
        r = pfad3(n, fund)
        if r is None: break
        geb += r["geb"]; aus += [(i, b) for i, b in r["aus"] if i < ende]
        # Ende des Pfads: geplatzt oder 5 Auszahlungen -> neue Eval am naechsten Tag
        if r["platzt"] is not None: n = r["platzt"] + 1
        elif len(r["aus"]) >= 5: n = r["aus"][-1][0] + 1
        else: break
    return aus, geb
starts = [i for i in range(0, N, 5) if TAGE[i] <= "2025-09-30"]
print("Funded | Konten | Auszahlungen/Jahr | Monate mit Auszahlung (Median / 25 %) | laengste Luecke Wochen | Netto/Jahr Median (10 % schlechteste)")
for fund in ("voll L2 P2 C1 B1 W1 N1 I1", "L1 P1 C1 B1 W1 N1 I1"):
    for k in (1, 2, 3, 5):
        A = []; M_ = []; G = []; NET = []
        for s in starts:
            ende = min(s + 252, N); alle = []; geb = 0.0
            for j in range(k):
                a, g = konto_lauf(s + 21 * j, ende, fund); alle += a; geb += g
            A.append(len(alle)); M_.append(len({MON[i] for i, _ in alle})); NET.append(sum(b for _, b in alle) - geb)
            tg = sorted({i for i, _ in alle}); pts = [s] + tg + [ende - 1]; G.append(max((D[pts[q + 1]] - D[pts[q]]).days / 7 for q in range(len(pts) - 1)))
        print(f"  {fund[:22]:22s} | {k} | {np.median(A):4.0f} | {np.median(M_):4.0f} / {np.percentile(M_, 25):4.0f} | {np.median(G):5.1f} | {np.median(NET):8,.0f} $ ({np.percentile(NET, 10):8,.0f} $)", flush=True)
