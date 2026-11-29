# r754b: Zufalls-Kontrolle zu r754: Wie viele "in beiden Zeitraeumen negative" Monate (von 4 Bots x 12 Monaten) entstehen, wenn die Monatsnamen zufaellig vertauscht werden?
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r752_wochentage.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("def pf(")], g)
BOTS = g["BOTS"]; rng = np.random.default_rng(7542); daten = []
for nm, (D, grenze, _) in BOTS.items():
    D = D[D.datum <= "2026-11-30"]; m = D.datum.dt.month.values - 1; lern = (D.datum < grenze).values; daten.append((D.R.values, m, lern))
def zaehle(perm):
    n = 0
    for R, m, lern in daten:
        mm = m.copy()
        if perm: mm[lern] = rng.permutation(mm[lern]); mm[~lern] = rng.permutation(mm[~lern])
        sl = np.bincount(mm[lern], weights=R[lern], minlength=12); sp = np.bincount(mm[~lern], weights=R[~lern], minlength=12); n += int(((sl < 0) & (sp < 0)).sum())
    return n
echt = zaehle(False); sim = np.array([zaehle(True) for _ in range(2000)])
print(f"Monate, die in Lernen UND Pruefen negativ sind: echt {echt}; Zufall Mittel {sim.mean():.1f}, 95 %-Grenze {np.quantile(sim, .95):.0f}; Anteil Zufall >= echt: {np.mean(sim >= echt):.2f}")
