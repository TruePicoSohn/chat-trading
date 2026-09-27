# Runde 237: KLEINES LIVE-KONTO skalieren (100 / 500 / 1.000 / 2.000 / 5.000 $). Kombi-Tagesergebnisse (L1 P1 C1 = eine "Einheit", C ohne News)
# per Monte Carlo (Monatsbloecke, 10.000 Pfade, 24 Monate). Zwei Varianten:
#  (a) MNQ ganze Kontrakte: Einheiten = floor(Konto / Kapital-je-Einheit), mind. 1; Ruin wenn Konto < 100 $ (Day-Margin ~50-100 $).
#  (b) teilbar (CFD/Mikro-Lots): Risiko r % des Kontos je Einheit-Stop (~190 $ = 3 x 63 $), stufenlos.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r236.py").read().split("EXTRA = {")[0])
p = np.zeros(len(TAGE))
for s, q in (("P", (1, 0, 0)), ("L", (1, 0, 0)), ("C", 1)):
    a, _ = serie({s: q, "HG": 0})
    if s == "C": a = np.where(nw, 0, a)
    p += a
M = pd.Series(p, index=pd.to_datetime(TAGE)); blocks = [g.to_numpy() for _, g in M.groupby(M.index.to_period("M"))]
eq = np.cumsum(p); print(f"Einheit (L1 P1 C1): 5J {p.sum():+,.0f} $, max. Rueckgang {(eq - np.maximum.accumulate(eq)).min():,.0f} $, schlechtester Tag {p.min():,.0f} $")
rng = np.random.default_rng(5); PF = 10000
def pfad():
    return np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), 24)])
paths = [pfad() for _ in range(PF)]
print("\n(a) MNQ ganze Kontrakte (1 Einheit = je 1 Kontrakt L, P, C):")
for start in (100, 500, 1000, 2000, 5000):
    for kap in (3000, 6000):
        ruin = 0; ende = []; zehn = []
        for pth in paths:
            k = start; t10 = None
            for i_, x in enumerate(pth):
                n = max(1, int(k // kap)); k += n * x
                if k < 100: ruin += 1; k = 0; break
                if t10 is None and k >= 10 * start: t10 = i_
            ende.append(k); zehn.append(t10 if t10 is not None else 9999)
        ende = np.array(ende); zehn = np.array(zehn)
        print(f"  Start {start:5d} $, 1 Einheit je {kap} $: RUIN {ruin / PF:5.1%} | Konto nach 24 M: Median {np.median(ende):>10,.0f} $ | x10 erreicht {np.mean(zehn < 9999):5.1%} (Median {np.median(zehn[zehn < 9999]) / 21 if (zehn < 9999).any() else float('nan'):.0f} Mon.)")
print("\n(b) teilbar (CFD/Mikro), Risiko je Tag-Einheit r % (Einheit-Stop ~190 $):")
for r in (0.5, 1.0, 2.0, 4.0):
    ruin = 0; ende = []; dd = []
    for pth in paths:
        k = 1.0; peak = 1.0; mdd = 0
        for x in pth:
            k *= 1 + (r / 100) * x / 190.0; peak = max(peak, k); mdd = min(mdd, k / peak - 1)
            if k < 0.2: ruin += 1; break
        ende.append(k); dd.append(mdd)
    ende = np.array(ende)
    print(f"  r {r:3.1f} %: Faktor nach 24 M Median x{np.median(ende):.2f} (5 % schlechteste x{np.percentile(ende, 5):.2f}) | max. Rueckgang Median {np.median(dd):.0%} | -80 % erreicht {ruin / PF:.1%}")
